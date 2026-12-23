# Organizador de Apps

Agrupa las aplicaciones de tu teléfono Android por familias, elige un nombre y un emoji y abre cada app desde su familia. La descarga es gratuita.

**[Página oficial de descarga, instalación y primeros pasos](https://ajcg13121981.github.io/OrganizadorDeApps-Releases/)**

- [Publicaciones oficiales](https://github.com/AJCG13121981/OrganizadorDeApps-Releases/releases)
- [Código QR para compartir](docs/material/QR-WhatsApp.png) · [alta resolución](docs/material/QR-OrganizadorDeApps.png) · [vectorial](docs/material/QR-OrganizadorDeApps.svg)
- [Cartel A4](docs/material/Cartel-A4.pdf) · [tarjeta A6](docs/material/Tarjeta-A6.pdf)
- [Guía de instalación](docs/material/Guia-Instalacion.pdf) · [guía de primeros pasos](docs/material/Guia-Primeros-Pasos.pdf)

El QR siempre abre la página oficial. La web comprueba la última publicación y la identidad de sus recursos antes de ofrecer la descarga.

## Contadores públicos

Una tarea diaria lee los contadores agregados de las APK oficiales. El [histórico en Git](https://github.com/AJCG13121981/OrganizadorDeApps-Releases/tree/historial-descargas/datos) incluye la hora UTC, la identidad de cada recurso y la diferencia entre lecturas. Una misma persona puede descargar un archivo varias veces. GitHub también cuenta las descargas de actualización y de prueba.

La tarea se programa a las 04:17 UTC en un runner estándar de Linux. GitHub puede retrasarla y puede suspenderla tras 60 días sin actividad del repositorio. En ese caso, el mantenedor puede volver a activar el flujo en **Actions → Observar descargas públicas → Enable workflow** y ejecutar **Run workflow** en `main`. El contador acumulado permite recuperar la diferencia entre lecturas, aunque se pierde el reparto por día durante la interrupción. [Documentación de GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
