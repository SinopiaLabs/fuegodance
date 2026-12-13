import * as Sentry from '@sentry/react'

// Sentry (proyecto fuegodance-web): solo en el build de producción servido desde
// el dominio real. En local y en otros hosts queda apagado. El DSN no es secreto.
const DOMINIOS = ['fuegodance.cl', 'www.fuegodance.cl', 'fuegodance.com', 'www.fuegodance.com']

if (import.meta.env.PROD && DOMINIOS.includes(window.location.hostname)) {
  Sentry.init({
    dsn: 'https://31b83f2502085a5f527ede0bbf6b8f79@o4512433645617152.ingest.us.sentry.io/4512596775731200',
    environment: 'produccion',
    integrations: [Sentry.browserTracingIntegration()],
    tracesSampleRate: 0.1,
    // Las trazas solo se unen con la API propia, nunca con terceros.
    tracePropagationTargets: [/^\/api\//],
  })
}
