// Asks for fresh values while someone is looking at them.
//
// Home Assistant doesn't tell an integration that a dashboard or an entity's
// dialog was opened, but it loads this file on every page. So this watches the
// frontend and sends `ofl/refresh` as soon as something of this integration
// comes on screen, then every REFRESH_MS while it stays there. The integration
// polls slowly the rest of the time.
//
// It relies on frontend internals that have been stable for years: the
// <home-assistant> element's `hass`, and the `location-changed` and
// `hass-more-info` events. If one of them goes away, only the slow poll is left.

const REFRESH_MS = 10_000;

interface RegistryEntry {
  entity_id: string;
  platform?: string;
  device_id?: string;
}

interface FrontendHass {
  entities?: Record<string, RegistryEntry>;
  panels?: Record<string, { component_name?: string }>;
  callWS<T>(msg: Record<string, unknown>): Promise<T>;
}

const frontend = () => (document.querySelector("home-assistant") as { hass?: FrontendHass } | null)?.hass;

const isOurs = (entity: RegistryEntry | undefined) => entity?.platform === "ofl";

let moreInfo: string | null = null; // entity whose dialog is open
let timer: number | undefined;
let generation = 0; // a slow answer about the previous page must not count

async function viewShowsUs(hass: FrontendHass): Promise<boolean> {
  const [panel, view, sub, id] = window.location.pathname.split("/").slice(1);
  const ours = Object.values(hass.entities ?? {}).filter(isOurs);
  if (panel === "config" && view === "devices" && sub === "device") return ours.some((e) => e.device_id === id);
  if (hass.panels?.[panel]?.component_name !== "lovelace") return false;

  if (ours.length === 0) return false;

  let config: { views?: { path?: string; strategy?: unknown }[]; strategy?: unknown };
  try {
    config = await hass.callWS({ type: "lovelace/config", url_path: panel === "lovelace" ? null : panel });
  } catch {
    return true; // an automatic dashboard: no stored cards to look through, we may well be on it
  }
  if (config.strategy) return true;
  const views = config.views ?? [];
  const shown = view ? (views.find((v) => v.path === view) ?? views[Number(view)]) : views[0];
  if (!shown) return false;
  if (shown.strategy) return true;
  const text = JSON.stringify(shown);
  return (
    text.includes('"custom:ofl-') ||
    ours.some((e) => text.includes(`"${e.entity_id}"`) || (!!e.device_id && text.includes(`"${e.device_id}"`)))
  );
}

async function look(): Promise<void> {
  const mine = ++generation;
  window.clearInterval(timer);
  timer = undefined;
  const hass = frontend();
  if (!hass || document.hidden) return;
  if (!(moreInfo && isOurs(hass.entities?.[moreInfo])) && !(await viewShowsUs(hass))) return;
  if (mine !== generation) return;

  const refresh = () => {
    // Not connected right now, or the integration is not loaded: the next one will do.
    frontend()?.callWS({ type: "ofl/refresh" }).catch(() => undefined);
  };
  refresh();
  timer = window.setInterval(refresh, REFRESH_MS);
}

function start(attempt = 0): void {
  // The page is still logging in when this file runs.
  const hass = frontend();
  if (!hass?.entities || !hass.panels) {
    if (attempt < 60) window.setTimeout(() => start(attempt + 1), 500);
    return;
  }
  window.addEventListener("location-changed", () => void look());
  window.addEventListener("popstate", () => void look());
  document.addEventListener("visibilitychange", () => void look());
  window.addEventListener("hass-more-info", (ev) => {
    moreInfo = (ev as CustomEvent<{ entityId?: string | null }>).detail?.entityId || null;
    void look();
  });
  window.addEventListener("dialog-closed", (ev) => {
    if ((ev as CustomEvent<{ dialog?: string }>).detail?.dialog !== "ha-more-info-dialog") return;
    moreInfo = null;
    void look();
  });
  void look();
}

start();
