# The change under test: how the muted content attribute affects the muted state of media elements
# (whatwg/html#12473). Firefox only (harness_firefox.py), with named setups instead of before/after.
import time

BEFORE_ARGS = []
AFTER_ARGS = []
BEFORE_EXTENSION = None
AFTER_EXTENSION = None
AFTER_INIT_JS = None
AFTER_LOAD_JS = None

# Every setup plays at zero output volume (media.volume_scale scales the audio output, not the
# element's volume, so the tab's sound indicator still follows the element's audibility).
QUIET = {'media.volume_scale': '0.0'}
SETUPS = {
    # Firefox Nightly with the shipped pref.
    'nightly-off': QUIET | {'dom.media.muted-state.enabled': False},
    'nightly-on': QUIET | {'dom.media.muted-state.enabled': True},
    # The prototype build (dom.media.muted-state.mode).
    'm0': QUIET | {'dom.media.muted-state.mode': 0},
    'm1': QUIET | {'dom.media.muted-state.mode': 1},
    'm3': QUIET | {'dom.media.muted-state.mode': 3},
}
BEFORE_PREFS = SETUPS['m0']
AFTER_PREFS = SETUPS['m3']

# Chrome-context access, to read the tab's sound indicator.
FIREFOX_ARGS = []
GECKODRIVER_ARGS = ['--allow-system-access']

TRACE_PREFIX = '__MUTEDTRACE__'

# Runs in every frame before page scripts. Logs, through console.debug (collected over BiDi from all
# frames), each script change of a media element's muted content attribute with the element's state
# before it and its muted IDL value after a microtask, the muted setter, play() calls and results,
# and media events.
INIT_JS = r"""
const PFX = '__MUTEDTRACE__';
const dbg = console.debug.bind(console);
const ids = new WeakMap();
const scriptMuted = new WeakSet();
let next = 0, count = 0;
const isMedia = el => el && (el.localName === 'video' || el.localName === 'audio') &&
  el.namespaceURI === 'http://www.w3.org/1999/xhtml';
const ID = Symbol.for('mutedtrace.id');
const id = el => {
  if (!ids.has(el)) { ids.set(el, ++next); try { Object.defineProperty(el, ID, {value: next}); } catch (e) {} }
  return ids.get(el);
};
// Elements detached when their attribute changed: log when they get connected later.
const watched = [];
let observer = null;
const watch = el => {
  watched.push(new WeakRef(el));
  if (observer) return;
  observer = new MutationObserver(() => {
    for (let i = watched.length - 1; i >= 0; i--) {
      const w = watched[i].deref();
      if (!w) { watched.splice(i, 1); continue; }
      if (w.isConnected) { watched.splice(i, 1); log('connect', {state: st(w)}); }
    }
  });
  const start = () => observer.observe(document, {childList: true, subtree: true});
  if (document.documentElement) start(); else document.addEventListener('readystatechange', start, {once: true});
};
const stack = () => (new Error().stack || '').split('\n').slice(2, 7).filter(Boolean).join(' | ');
const st = el => ({tag: el.localName, id: id(el), conn: el.isConnected, ns: el.networkState,
  rs: el.readyState, paused: el.paused, muted: el.muted, vol: el.volume, attr: el.hasAttribute('muted'),
  autoplay: el.hasAttribute('autoplay'), src: !!(el.currentSrc || el.getAttribute('src') || el.srcObject),
  smuted: scriptMuted.has(el), ua: navigator.userActivation ? navigator.userActivation.isActive : null});
const log = (ev, o) => {
  if (++count > 400) return;
  try { dbg(PFX + JSON.stringify(Object.assign({ev, t: Math.round(performance.now()),
    top: window === window.top, origin: location.origin}, o))); } catch (e) {}
};
const native = (fn, orig) => {
  try { Object.defineProperty(fn, 'toString', {value: () => Function.prototype.toString.call(orig)}); } catch (e) {}
  return fn;
};
const wrap = (name, nameIndex, kind) => {
  const orig = Element.prototype[name];
  if (!orig) return;
  Element.prototype[name] = native(function (...args) {
    const n = args[nameIndex];
    if (!isMedia(this) || typeof n !== 'string' || n.toLowerCase() !== 'muted') return orig.apply(this, args);
    const before = st(this), stk = stack(), el = this;
    const r = orig.apply(this, args);
    const sync = {muted: el.muted, attr: el.hasAttribute('muted')};
    const op = kind === 'toggle' ? (el.hasAttribute('muted') ? 'add' : 'remove') : kind;
    if (!before.conn) watch(el);
    queueMicrotask(() => log('attr', {op, api: name, before, sync, after: {muted: el.muted, attr: el.hasAttribute('muted')}, stack: stk}));
    return r;
  }, orig);
};
wrap('setAttribute', 0, 'add');
wrap('setAttributeNS', 1, 'add');
wrap('toggleAttribute', 0, 'toggle');
wrap('removeAttribute', 0, 'remove');
wrap('removeAttributeNS', 1, 'remove');
const P = HTMLMediaElement.prototype;
const dm = Object.getOwnPropertyDescriptor(P, 'defaultMuted');
Object.defineProperty(P, 'defaultMuted', Object.assign({}, dm, {set: native(function (v) {
  const before = st(this), stk = stack(), el = this;
  dm.set.call(this, v);
  const sync = {muted: el.muted, attr: el.hasAttribute('muted')};
  if (!before.conn) watch(el);
  queueMicrotask(() => log('attr', {op: v ? 'add' : 'remove', api: 'defaultMuted', before, sync, after: {muted: el.muted, attr: el.hasAttribute('muted')}, stack: stk}));
}, dm.set)}));
const md = Object.getOwnPropertyDescriptor(P, 'muted');
Object.defineProperty(P, 'muted', Object.assign({}, md, {set: native(function (v) {
  scriptMuted.add(this);
  if (count < 400) log('setmuted', {value: !!v, before: st(this), stack: stack()});
  md.set.call(this, v);
}, md.set)}));
const play = P.play;
P.play = native(function () {
  const before = st(this), stk = stack(), el = this;
  const p = play.call(this);
  log('play', {before, stack: stk});
  p.then(() => log('playok', {state: st(el)}), e => log('playfail', {name: e && e.name, state: st(el)}));
  return p;
}, play);
for (const type of ['playing', 'pause', 'volumechange']) {
  addEventListener(type, e => { if (isMedia(e.target)) log('event:' + type, {state: st(e.target)}); }, true);
}
"""

# State of the media elements in the top-level document.
MEDIA_JS = """() => Array.from(document.querySelectorAll('video, audio')).slice(0, 30).map(el => ({
  tag: el.localName, id: el[Symbol.for('mutedtrace.id')] || null, muted: el.muted, attr: el.hasAttribute('muted'), paused: el.paused, vol: el.volume,
  ct: Math.round(el.currentTime * 10) / 10, rs: el.readyState, ns: el.networkState,
  vis: (r => r.width > 20 && r.height > 10)(el.getBoundingClientRect())}))"""

# Up to 3 visible play controls in the top-level document: media elements with native controls
# that are paused, then buttons named "play". No links that navigate, no form submit buttons.
CANDIDATES_JS = r"""() => {
  const PLAY = /(^|[^a-z])play([^a-z]|$)|play[-_ ]?(button|btn|icon)|big-play|playbutton|playbtn|plyr__control--overlaid|ytp-large-play/i;
  const NOT = /playlist|display|replay|autoplay|play ?store|google play|gameplay|player-?ad|screenplay|playground|playoff|player[-_]?wrap/i;
  const visible = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width >= 12 && r.height >= 12 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.05; };
  const out = [];
  for (const m of document.querySelectorAll('video[controls], audio[controls]'))
    if (m.paused && visible(m)) out.push(m);
  const label = el => [el.getAttribute('aria-label'), el.getAttribute('title'),
    typeof el.className === 'string' ? el.className : (el.className && el.className.baseVal) || '',
    el.id, (el.textContent || '').trim().slice(0, 30)].filter(Boolean).join(' ');
  for (const el of document.querySelectorAll('button, [role=button], [aria-label], [title], [class*=play i], [id*=play i]')) {
    if (out.length >= 6) break;
    const l = label(el);
    if (!PLAY.test(l) || NOT.test(l) || !visible(el)) continue;
    const a = el.closest('a[href]');
    if (a && !/^(#|javascript:)/i.test(a.getAttribute('href').trim())) continue;
    if (el.closest('form') && (el.type === 'submit' || el.localName === 'input')) continue;
    if (out.some(o => o.contains(el) || el.contains(o))) continue;
    out.push(el);
  }
  return out.slice(0, 3);
}"""


# Embedded video and audio players whose iframes get clicked too (ads never: only these match).
PLAYER_FRAMES = (r'^https?://(player\.vimeo\.com/video/|(www\.)?youtube(-nocookie)?\.com/embed/|'
    r'(www\.)?dailymotion\.com/embed/|geo\.dailymotion\.com/player|players\.brightcove\.net/|'
    r'(cdn\.jwplayer\.com|content\.jwplatform\.com)/players/|fast\.wistia\.(net|com)/embed/|'
    r'iframe\.mediadelivery\.net/embed/|player\.twitch\.tv/|embed\.ted\.com/|w\.soundcloud\.com/player|'
    r'bandcamp\.com/EmbeddedPlayer|(www\.)?mixcloud\.com/widget|player\.simplecast\.com/|'
    r'embed\.podcasts\.apple\.com/|html5-player\.libsyn\.com/|(www\.)?buzzsprout\.com/|'
    r'open\.spotify\.com/embed|player\.megaphone\.fm/|omny\.fm/.*/embed|iframe\.videodelivery\.net/|'
    r'customer-[a-z0-9]+\.cloudflarestream\.com/|play\.vidyard\.com/|streamable\.com/e/|'
    r'rumble\.com/embed/|(www\.)?loom\.com/embed/)')
FRAMES_JS = """(re) => Array.from(document.querySelectorAll('iframe')).filter(f => {
  const r = f.getBoundingClientRect(); return new RegExp(re, 'i').test(f.src) && r.width >= 200 && r.height >= 100;
}).slice(0, 2)"""


# Accepts a cookie consent dialog with a script click (no user activation): known consent platforms
# by selector, then a button labeled accept/agree/allow all inside a container that looks like a
# consent banner. Returns the name of what was clicked, or null. Searches open shadow roots too.
CONSENT_JS = r"""() => {
  const KNOWN = [
    ['onetrust', '#onetrust-accept-btn-handler'],
    ['cookiebot', '#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll, #CybotCookiebotDialogBodyButtonAccept'],
    ['didomi', '#didomi-notice-agree-button'],
    ['quantcast', '.qc-cmp2-summary-buttons button[mode=primary]'],
    ['usercentrics', '[data-testid=uc-accept-all-button]'],
    ['trustarc', '#truste-consent-button'],
    ['google-fc', '.fc-cta-consent'],
    ['cookieyes', '.cky-btn-accept'],
    ['complianz', '.cmplz-accept'],
    ['borlabs', '[data-borlabs-cookie-accept-all], ._brlbs-btn-accept-all'],
    ['iubenda', '.iubenda-cs-accept-btn'],
    ['osano', '.osano-cm-accept-all'],
    ['klaro', '.cm-btn-accept-all'],
    ['axeptio', '#axeptio_btn_acceptAll'],
    ['moove', '.moove-gdpr-infobar-allow-all'],
    ['cookie-notice', '#cn-accept-cookie'],
    ['cookiefirst', '[data-cookiefirst-action=accept]'],
    ['termly', '[data-tid=banner-accept]'],
    ['youtube', 'button[aria-label^="Accept all" i], button[aria-label^="Acceptera alla" i]'],
  ];
  const ACCEPT = /^\s*(accept( all| all cookies| cookies)?|allow( all)?( cookies)?|agree( and (close|continue))?|i agree|i accept|got it|ok(ay)?|acceptera( alla)?( cookies)?|godkänn( alla)?( cookies)?|tillåt alla( cookies)?|jag godkänner|alle akzeptieren|akzeptieren|zustimmen|alle zulassen|tout accepter|accepter( et fermer)?|j'accepte|aceptar( todo| todas)?|accetta( tutto| tutti)?|accetto|alles accepteren|accepteren|akceptuję|zgadzam się|aceitar( todos)?|hyväksy( kaikki)?|godta( alle)?|accepter alle|tillad alle)\s*[.!]?\s*$/i;
  const CONTAINER = /cookie|consent|gdpr|cmp|privacy|banner|notice/i;
  const visible = el => { const r = el.getBoundingClientRect(); const st = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && st.visibility !== 'hidden' && st.display !== 'none'; };
  const roots = [document];
  for (let i = 0; i < roots.length && i < 50; i++)
    for (const el of roots[i].querySelectorAll('*')) if (el.shadowRoot) roots.push(el.shadowRoot);
  for (const [name, sel] of KNOWN)
    for (const root of roots) { const el = root.querySelector(sel); if (el && visible(el)) { el.click(); return name; } }
  for (const root of roots)
    for (const el of root.querySelectorAll('button, [role=button], a[href="#"], a:not([href]), input[type=button], input[type=submit]')) {
      const label = (el.innerText || el.value || el.getAttribute('aria-label') || '').trim();
      if (!label || label.length > 40 || !ACCEPT.test(label) || !visible(el)) continue;
      let c = el, hit = false;
      for (let d = 0; c && d < 8; d++, c = c.parentElement || (c.getRootNode && c.getRootNode().host)) {
        const id = (c.id || '') + ' ' + (typeof c.className === 'string' ? c.className : '') + ' ' + (c.getAttribute && (c.getAttribute('aria-label') || '') || '');
        const pos = c.nodeType === 1 ? getComputedStyle(c).position : '';
        if (CONTAINER.test(id) || pos === 'fixed' || pos === 'sticky') { hit = true; break; }
      }
      if (hit) { el.click(); return 'generic'; }
    }
  return null;
}"""


def accept_consent(driver):
    """Accept a consent dialog in the top-level document or in a consent iframe (Sourcepoint and
    similar host the dialog in an iframe). Returns what was clicked, or None."""
    from selenium.webdriver.common.by import By
    try:
        got = driver.execute_script(f'return ({CONSENT_JS})()')
        if got:
            return got
        for fr in driver.find_elements(By.CSS_SELECTOR, 'iframe[id^="sp_message_iframe"], iframe[src*="consent"], iframe[src*="cmp"], iframe[title*="consent" i], iframe[title*="privacy" i]')[:3]:
            try:
                driver.switch_to.frame(fr)
                got = driver.execute_script(f'return ({CONSENT_JS})()')
            finally:
                driver.switch_to.default_content()
            if got:
                return 'frame:' + got
    except Exception:
        try:
            driver.switch_to.default_content()
        except Exception:
            pass
    return None


def audible(driver, seconds=2.0):
    """Whether the tab's sound indicator showed sound, and whether autoplay was blocked, over a few
    polls."""
    sound = blocked = False
    end = time.time() + seconds
    with driver.context(driver.CONTEXT_CHROME):
        while True:
            s = driver.execute_script("const t = gBrowser.selectedTab; return [t.hasAttribute('soundplaying'), t.hasAttribute('activemedia-blocked')]")
            sound, blocked = sound or s[0], blocked or s[1]
            if time.time() > end:
                break
            time.sleep(0.5)
    return {'sound': sound, 'blocked': blocked}


def steps(driver, rec, c):
    """After load: read the sound indicator and media state, then click up to 3 play controls with
    WebDriver actions (user activation), reading both again after each."""
    from selenium.webdriver.common.action_chains import ActionChains
    from selenium.webdriver.common.actions.action_builder import ActionBuilder
    rec['consent'] = accept_consent(driver)
    if rec['consent']:
        time.sleep(2)
    rec['load'] = audible(driver) | {'media': driver.execute_script(f'return ({MEDIA_JS})()')}
    url = driver.current_url
    clicks = []
    try:
        cands = driver.execute_script(f'return ({CANDIDATES_JS})()') or []
    except Exception:
        cands = []
    for el in cands:
        step = {}
        try:
            step['what'] = driver.execute_script("const e = arguments[0]; return e.localName + (e.controls ? '[controls]' : '')", el)
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'})", el)
            time.sleep(0.3)
            try:
                ActionChains(driver).move_to_element(el).click().perform()
                step['how'] = 'actions'
            except Exception:
                r = driver.execute_script("const r = arguments[0].getBoundingClientRect(); const c = (v, max) => Math.min(Math.max(v, 1), max - 2); "
                                          "return [c(r.x + r.width / 2, innerWidth), c(r.y + r.height / 2, innerHeight)]", el)
                ab = ActionBuilder(driver)
                ab.pointer_action.move_to_location(int(r[0]), int(r[1])).click()
                ab.perform()
                step['how'] = 'coordinates'
            time.sleep(3)
            if driver.current_url != url:
                step['navigated'] = True
                clicks.append(step)
                break
            step |= audible(driver)
            step['media'] = driver.execute_script(f'return ({MEDIA_JS})()')
        except Exception as e:
            step['error'] = type(e).__name__
        clicks.append(step)
    if not any(c.get('navigated') for c in clicks):
        try:
            frames = driver.execute_script(f'return ({FRAMES_JS})(arguments[0])', PLAYER_FRAMES) or []
        except Exception:
            frames = []
        for fr in frames:
            step = {}
            try:
                step['what'] = 'iframe:' + driver.execute_script(
                    "return new URL(arguments[0].src).hostname", fr)
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'})", fr)
                time.sleep(0.3)
                driver.switch_to.frame(fr)
                try:
                    step['consent'] = driver.execute_script(f'return ({CONSENT_JS})()')
                    if step['consent']:
                        time.sleep(1.5)
                    inner = driver.execute_script(f'return ({CANDIDATES_JS})()') or []
                    if inner:
                        ActionChains(driver).move_to_element(inner[0]).click().perform()
                        step['how'] = 'actions-in-frame'
                finally:
                    driver.switch_to.default_content()
                if 'how' not in step:
                    ActionChains(driver).move_to_element(fr).click().perform()
                    step['how'] = 'frame-center'
                time.sleep(3)
                if driver.current_url != url:
                    step['navigated'] = True
                    clicks.append(step)
                    break
                step |= audible(driver)
            except Exception as e:
                step['error'] = type(e).__name__
                try:
                    driver.switch_to.default_content()
                except Exception:
                    pass
            clicks.append(step)
    rec['clicks'] = clicks
    time.sleep(0.5)
    if driver.current_url.startswith('http://127.0.0.1:'):
        rec['results'] = driver.execute_script('return window.__results || null')


EXTRA_MEASURE_JS = None
IGNORE_MESSAGES = None
SANITY_PAGE = None
SANITY_JS = None


def classify(r):
    return None

SKIP_FRAMES = True
