"use strict";
const project = "AJCG13121981/OrganizadorDeApps-Releases";
const gh = "https://github.com/" + project + "/releases";
const api = "https://api.github.com/repos/" + project + "/releases/latest";
const record = "https://raw.githubusercontent.com/" + project + "/historial-descargas/datos/vigente.json";
const official = "https://ajcg13121981.github.io/OrganizadorDeApps-Releases/";
const message = "Organizador de Apps es gratis. Agrupa las aplicaciones de tu Android por familias y tenlas siempre a mano. " + official;
const $ = id => document.getElementById(id);
let current, busy = false, verified = 0;
async function json(url) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 12000);
  try {
    const res = await fetch(url, {cache:"no-store", credentials:"omit", signal:controller.signal, referrerPolicy:"no-referrer"});
    if (!res.ok) throw new Error(String(res.status));
    return await res.json();
  } finally { clearTimeout(timer); }
}
async function check(download = false) {
  if (busy) return;
  busy = true;
  const before = current;
  $("download").disabled = true;
  $("retry").disabled = true;
  if (download) $("status").textContent = "Comprobando la descarga…";
  try {
    const [release, card] = await Promise.all([json(api), json(record)]);
    const apk = release.assets.filter(a => a.name === "OrganizadorDeApps.apk");
    const manifest = release.assets.filter(a => a.name === "actualizacion.json");
    const tag = release.tag_name;
    if (release.draft !== false || release.prerelease !== false || !/^v\d+\.\d+\.\d+$/.test(tag) ||
        !card.available || card.tag !== tag || card.release !== release.id || card.published !== release.published_at ||
        apk.length !== 1 || manifest.length !== 1 || manifest[0].state !== "uploaded" ||
        manifest[0].id !== card.manifest || manifest[0].digest !== card.manifestDigest ||
        apk[0].state !== "uploaded" || apk[0].id !== card.asset || apk[0].size !== card.size ||
        !Number.isInteger(card.minSdk) || card.minSdk < 26 || !/^[a-f0-9]{64}$/.test(card.sha256) ||
        apk[0].digest !== "sha256:"+card.sha256 ||
        apk[0].browser_download_url !== gh+"/download/"+tag+"/OrganizadorDeApps.apk") throw Error("metadata");
    current = card.asset;
    verified = Date.now();
    const platforms = {26:"8.0",27:"8.1",28:"9",29:"10",30:"11",31:"12",32:"12L",33:"13",34:"14",35:"15",36:"16"};
    $("version").textContent = tag.slice(1);
    $("size").textContent = (card.size/1000000).toLocaleString("es-ES",{minimumFractionDigits:2,maximumFractionDigits:2})+" MB";
    $("android").textContent = platforms[card.minSdk] ? "Android "+platforms[card.minSdk]+" o posterior" : "Android API "+card.minSdk+" o posterior";
    $("date").textContent = new Intl.DateTimeFormat("es-ES",{day:"numeric",month:"long",year:"numeric",timeZone:"Europe/Madrid"}).format(new Date(card.published));
    $("meta").hidden = false;
    $("status").textContent = download && before !== current ? "Hay una nueva versión. Revisa los datos y pulsa Descargar gratis." : "";
    $("download").disabled = false;
    $("retry").hidden = true;
    if (download && before === current) window.location.assign(gh+"/latest/download/OrganizadorDeApps.apk");
  } catch (e) {
    current = null;
    $("meta").hidden = true;
    $("status").textContent = e.message === "404" ? "Ahora mismo no hay una descarga pública disponible." :
      e.message === "403" || e.message === "429" ? "GitHub ha limitado las consultas. Vuelve a intentarlo más tarde." :
      "No se ha podido confirmar la descarga. Comprueba tu conexión o vuelve más tarde.";
    $("retry").hidden = false;
  } finally {
    busy = false;
    $("retry").disabled = false;
  }
}
$("download").addEventListener("click",()=>check(true));
$("retry").addEventListener("click",()=>check());
document.addEventListener("visibilitychange",()=>{if (!document.hidden && Date.now()-verified>60000) check();});
window.addEventListener("pageshow",e=>{if(e.persisted) check();});
window.addEventListener("offline",()=>{current=null;$("download").disabled=true;$("meta").hidden=true;$("status").textContent="Sin conexión. Puedes seguir leyendo las guías.";$("retry").hidden=false;});
window.addEventListener("online",()=>check());
async function copy() {
  try {
    await navigator.clipboard.writeText(official);
    $("share-status").textContent = "Enlace copiado.";
  } catch {
    $("manual").hidden = false;
    $("url").focus(); $("url").select();
    $("share-status").textContent = "Copia el enlace seleccionado.";
  }
}
$("copy").addEventListener("click",copy);
$("share").addEventListener("click",async()=>{
  if (!navigator.share) return copy();
  try { await navigator.share({title:"Organizador de Apps",text:"Organiza las aplicaciones de tu Android por familias. Gratis.",url:official}); }
  catch(e){if(e.name!=="AbortError") await copy();}
});
$("whatsapp").href="https://wa.me/?text="+encodeURIComponent(message);
check();
