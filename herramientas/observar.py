"""Observaciones públicas de APK. Uso: python observar.py DIRECTORIO [--baseline ARCHIVO]."""
import argparse
import hashlib
import time
import datetime as dt
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen, HTTPRedirectHandler, build_opener

REPO = "AJCG13121981/OrganizadorDeApps-Releases"
API = "https://api.github.com/repos/" + REPO
WEB = "https://github.com/" + REPO + "/releases/download/"
APK = "OrganizadorDeApps.apk"
CERT = "F19D61BC1C61CCFF491A15F5961AE1B8AFAB6AADDD2A417E68E72764B9E6062C"
TAG = re.compile(r"v(?:0|[1-9]\d{0,4})(?:\.(?:0|[1-9]\d{0,4})){2}$")

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

def obj(path, default=None):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8-sig"))
    return default

def put(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, path)

class SinRedireccion(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def fetch(url, limit=12_000_000, expected=None):
    headers = {"User-Agent":"OrganizadorDeApps-distribucion", "Accept":"application/json",
               "Cache-Control":"no-cache", "X-GitHub-Api-Version":"2022-11-28"}
    op = urlopen
    if url.startswith(API+"/") and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
        op = build_opener(SinRedireccion()).open
    for attempt in range(3):
        try:
            with op(Request(url,headers=headers),timeout=15) as response:
                if urlparse(response.url).scheme != "https":
                    raise ValueError("Redirección inesperada")
                raw = response.read(limit+1)
            break
        except HTTPError as exc:
            if attempt==2 or exc.code not in (403,429,500,502,503,504):
                print("Respuesta HTTP",exc.code,"en",urlparse(url).hostname)
                raise
        except (URLError,TimeoutError):
            if attempt==2:
                raise
        time.sleep(2**(attempt+1))
    if len(raw)>limit or expected is not None and "sha256:"+hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError("Longitud o huella de metadatos inesperada")
    return json.loads(raw)

def releases():
    found = []
    for page in range(1, 1001):
        batch = fetch(f"{API}/releases?per_page=100&page={page}")
        if not isinstance(batch, list):
            raise ValueError("Lista incompleta")
        found.extend(r for r in batch if not r["draft"] and not r["prerelease"])
        if len(batch) < 100:
            if len({r["id"] for r in found}) != len(found):
                raise ValueError("Las páginas cambiaron durante la consulta")
            return found
    raise ValueError("Paginación incompleta")

def asset_rows(items):
    rows = {}
    for release in items:
        if release["draft"] or release["prerelease"]:
            continue
        tag = release["tag_name"]
        if not TAG.fullmatch(tag):
            continue
        if not isinstance(release["assets"], list) or not release["published_at"]:
            raise ValueError("Metadatos incompletos")
        assets = [a for a in release["assets"] if a["name"] == APK]
        if not assets:
            continue
        if len(assets) != 1:
            raise ValueError("APK ambigua")
        a = assets[0]
        if (a["state"] != "uploaded" or a["browser_download_url"] != WEB+tag+"/"+APK or
                type(a["size"]) != int or a["size"] <= 0 or type(a["download_count"]) != int or a["download_count"] < 0):
            raise ValueError("Recurso incompleto")
        digest = a.get("digest")
        if digest and not re.fullmatch("sha256:[0-9a-f]{64}", digest):
            raise ValueError("Digest inesperado")
        key = str(a["id"])
        if key in rows:
            raise ValueError("Identificador duplicado")
        rows[key] = dict(asset=a["id"], release=release["id"], version=tag[1:], tag=tag, name=APK,
            published=release["published_at"], created=a.get("created_at"), size=a["size"],
            sha256=digest[7:] if digest else None, count=a["download_count"], state="publicada")
    return rows

def compare(rows, previous, prior_time):
    for key, old in previous.items():
        if key not in rows:
            rows[key] = dict(old, state="fuera de la lista pública estable", delta=None)
        else:
            row = rows[key]
            if any(row[k] != old[k] for k in ("release","size","sha256") if old[k] is not None):
                raise ValueError("El mismo ID ha cambiado de identidad")
            if row["count"] < old["count"]:
                raise ValueError("Contador regresivo. Revisar la lectura")
            row["delta"] = row["count"] - old["count"]
    for key,row in rows.items():
        if key not in previous:
            row["delta"] = row["count"] if prior_time and row["created"] and row["created"] >= prior_time else None
    return rows

def metadata(items):
    try:
        try:
            latest = fetch(API + "/releases/latest")
        except HTTPError as e:
            if e.code == 404:
                return {"available":False}
            raise
        release = next(r for r in items if r["id"] == latest["id"] and not r["draft"] and not r["prerelease"])
        row = next(iter(asset_rows([release]).values()))
        manifest_asset, = [a for a in release["assets"] if a["name"] == "actualizacion.json" and a["state"] == "uploaded"]
        url = WEB + row["tag"] + "/actualizacion.json"
        if manifest_asset["browser_download_url"] != url:
            raise ValueError("Manifiesto ajeno")
        digest = manifest_asset.get("digest")
        if not digest or not re.fullmatch("sha256:[0-9a-f]{64}", digest):
            raise ValueError("Manifiesto sin huella")
        data = fetch(url, 16384, expected=digest)
        if not (data["schemaVersion"] == 1 and data["applicationId"] == "com.angel.organizadordeapps"
                and data["apkFileName"] == APK and data["versionName"] == row["version"]
                and data["releaseTag"] == row["tag"] and data["sizeBytes"] == row["size"]
                and data["sha256"].lower() == row["sha256"] and data["certificateSha256"].upper() == CERT
                and type(data["minSdk"]) == int and data["minSdk"] >= 26 and type(data["versionCode"]) == int
                and data["versionCode"] >= 5):
            raise ValueError("Manifiesto incoherente")
        return {"available":True, **{k:row[k] for k in ("release","asset","tag","size","sha256","published")},
                "minSdk":data["minSdk"], "code":data["versionCode"], "manifest":manifest_asset["id"],
                "manifestDigest":manifest_asset.get("digest")}
    except (StopIteration, KeyError, ValueError):
        return {"available":False}

def capture(folder, baseline=None):
    folder.mkdir(exist_ok=True, parents=True)
    index = obj(folder/"indice.json", {"schema":1,"months":[]})
    previous = {}
    when = utc()
    if index["months"]:
        last = obj(folder/(index["months"][-1]+".json"))[-1]
        previous = {str(r["asset"]):r for r in last["rows"]}
        if when <= last["utc"]:
            raise ValueError("La fecha no avanza")
    else:
        last = None
    items = releases()
    rows = asset_rows(items)
    for key,old in previous.items():
        if key in rows or old["state"] != "publicada":
            continue
        try:
            still = fetch(f"{API}/releases/{old['release']}")
        except HTTPError as e:
            if e.code != 404:
                raise
        else:
            if key in asset_rows([still]):
                raise ValueError("Listado público incompleto")
    if baseline:
        if last:
            raise ValueError("Ya existe una base inicial")
        proof = obj(baseline)
        for key,row in rows.items():
            a, = [a for r in proof["releases"] if not r["draft"] and not r["pre"] and r["id"]==row["release"]
                  for a in r["assets"] if a["id"]==row["asset"]]
            row["count"] = a["download_count"]
        when = proof["utc"]
    card = metadata(items)
    measured = compare(rows,previous,last["utc"] if last else None)
    month = when[:7]
    points = obj(folder/(month+".json"), [])
    points.append({"utc":when,"rows":sorted(measured.values(),key=lambda r:r["asset"]),
                   "latest":card.get("tag") if card["available"] else None})
    if month not in index["months"]:
        index["months"].append(month)
    index.update(baseline=index.get("baseline",when),last=when,status="OK")
    put(folder/(month+".json"),points)
    put(folder/"vigente.json",card)
    put(folder/"indice.json",index)
    put(folder/"estado.json",{"utc":when,"ok":True})
    print("Observación completa:",when)

if __name__ == "__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("folder",type=Path)
    cli.add_argument("--baseline",type=Path)
    args=cli.parse_args()
    try:
        capture(args.folder,args.baseline)
    except Exception as e:
        # El workflow descarta cambios parciales y solo registra el estado del error.
        print("Consulta fallida:",type(e).__name__)
        raise SystemExit(1)
