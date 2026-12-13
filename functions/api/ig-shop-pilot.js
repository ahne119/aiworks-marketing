// AI WORKS: single-account, single-post pilot. Never returns tokens.
const account = 'shoppingpick.daily';
// One new scheduled verification item; the first test asset is not executable on this route.
const slot = 'shoppingpick-daily:cable-drawer:1';
const caption = '서랍 속 충전선, 한 더미 대신 세 칸으로 나눠보세요.\n\n① 자주 쓰는 선은 앞쪽에.\n② 예비 선은 뒤쪽에. 양끝이 보이게 느슨하게 감아 두세요.\n③ 용도를 모르는 선은 따로. 연결할 기기를 확인한 뒤 이름표를 붙이세요.\n\n새 정리함이 없어도 작은 상자나 종이 칸막이로 시작할 수 있어요.\n\n#쇼핑발견 #케이블정리 #서랍정리';
const fail = (status, code) => Object.assign(new Error(code), { status, code });
function send(state, status = 200) {
  return Response.json(state, { status, headers: { 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' } });
}
async function equal(a, b) {
  if (!a || !b || a.length > 512) return false;
  const enc = new TextEncoder();
  const [x, y] = await Promise.all([a, b].map(v => crypto.subtle.digest('SHA-256', enc.encode(v))));
  const xx = new Uint8Array(x), yy = new Uint8Array(y);
  return xx.reduce((v,c,i) => v | (c ^ yy[i]), 0) === 0;
}
function id(x) { return typeof x === 'string' && /^\d{1,30}$/.test(x); }
async function graph(env, path, query, form) {
  const url = new URL('https://graph.facebook.com/' + (env.IG_GRAPH_VERSION || 'v27.0') + '/' + path);
  if (query) url.search = new URLSearchParams(query);
  const credential = env.IG_META_TOKEN.trim();
  if (!credential || /[\s\x00-\x1f\x7f]/u.test(credential)) throw fail(503, 'meta_secret_invalid_format');
  let resp, data;
  try {
    resp = await fetch(url.href, {
      method: form ? 'POST' : 'GET', redirect: 'manual', signal: AbortSignal.timeout(12000),
      headers: { Authorization: 'Bearer ' + credential },
      ...(form ? { body: new URLSearchParams(form) } : {})
    });
  } catch (err) {
    throw fail(502, err?.name === 'TimeoutError' || err?.name === 'AbortError' ? 'meta_transport_timeout' : 'meta_transport_failed');
  }
  if (resp.status >= 300 && resp.status < 400) throw fail(502, 'meta_redirect_rejected');
  try { data = await resp.json(); } catch { throw fail(502, 'meta_response_not_json'); }
  if (!resp.ok || data?.error) {
    if (data?.error?.code === 190) throw fail(502, 'meta_reconnect_required');
    if (data?.error?.code === 10 || data?.error?.code === 200) throw fail(502, 'meta_permission_missing');
    throw fail(502, 'meta_request_failed');
  }
  return data;
}
async function verifyAccount(env) {
  const profile = await graph(env, env.IG_ACCOUNT_ID, { fields: 'id,username' });
  if (profile?.id !== env.IG_ACCOUNT_ID || profile?.username?.toLowerCase() !== account) {
    throw fail(409, 'account_mismatch');
  }
}
async function verifyPost(env, mediaId) {
  const m = await graph(env, mediaId, { fields: 'id,permalink,media_type,username' });
  let u;
  try { u = new URL(m?.permalink); } catch { throw fail(502, 'permalink_unverified'); }
  if (m?.id !== mediaId || m?.media_type !== 'IMAGE' || m?.username?.toLowerCase() !== account ||
      u.origin !== 'https://www.instagram.com' || !/^\/p\/[A-Za-z0-9_-]+\/?$/.test(u.pathname)) {
    throw fail(502, 'permalink_unverified');
  }
  return u.origin + u.pathname;
}
export async function onRequest({ request, env }) {
  let stage;
  try {
    if (env.IG_PILOT_ENABLED !== 'yes' || !env.IG_PILOT_KEY || env.IG_PILOT_KEY.length < 32) return send({ error: 'not_found' }, 404);
    if (!await equal(request.headers.get('Authorization'), 'Bearer ' + env.IG_PILOT_KEY)) return send({ error:'unauthorized' }, 401);
    if (!['GET','POST'].includes(request.method)) return send({ error:'method_not_allowed' }, 405);
    if (!env.IG_PILOT_DB || !env.IG_META_TOKEN || !id(env.IG_ACCOUNT_ID) ||
        !/^v\d{1,2}\.\d$/.test(env.IG_GRAPH_VERSION || 'v27.0')) throw fail(503, 'pilot_not_configured');
    await verifyAccount(env);
    const db = env.IG_PILOT_DB;
    const get = () => db.prepare('SELECT state, media_id FROM ig_pilot_publications WHERE slot = ?').bind(slot).first();
    let row = await get();
    if (row?.state === 'published') {
      if (!id(row.media_id)) throw fail(502,'permalink_unverified');
      return send({ account, state: 'published', permalink: await verifyPost(env, row.media_id) });
    }
    if (request.method === 'GET') return send({ account, state: row?.state || 'ready', job: 'cable-drawer-v1' });
    if (request.headers.get('X-AI-Works-Publish') !== 'cable-drawer-v1') throw fail(400, 'explicit_test_confirmation_required');
    if (row) throw fail(409, 'attempt_exists_do_not_retry');
    const at = Date.parse(env.IG_PILOT_RUN_AT || '');
    if (!Number.isFinite(at) || Date.now() < at || Date.now() > at + 30 * 60 * 1000) throw fail(409, 'outside_scheduled_window');
    if (env.IG_PILOT_PUBLISH !== 'yes') throw fail(409, 'publishing_disabled');
    const image = new URL(env.IG_PILOT_IMAGE_URL || 'https://invalid.invalid');
    // Media is a single known JPEG from this deployment, not user-supplied request data.
    if (image.origin !== new URL(request.url).origin || image.pathname !== '/ig-pilot/cable-drawer.jpg' ||
        image.protocol !== 'https:' || image.search || image.hash || image.username || image.password) throw fail(503, 'pilot_image_not_configured');
    const lock = await db.prepare("INSERT OR IGNORE INTO ig_pilot_publications (slot,state) VALUES (?,'locked')").bind(slot).run();
    if (lock.meta.changes !== 1) throw fail(409, 'attempt_exists_do_not_retry');
    stage = 'locked';
    const container = await graph(env, env.IG_ACCOUNT_ID + '/media', null, { image_url: image.href, caption });
    if (!id(container?.id)) throw fail(502,'container_unverified');
    const prepared = await db.prepare("UPDATE ig_pilot_publications SET state='prepared', media_id=?, updated_at=CURRENT_TIMESTAMP WHERE slot=? AND state='locked'").bind(container.id, slot).run();
    if (prepared.meta.changes !== 1) throw fail(502, 'container_not_recorded');
    stage = 'prepared';
    let status;
    for (let attempt = 0; attempt < 3; attempt++) {
      if (attempt) await new Promise(resolve => setTimeout(resolve, 1200));
      status = (await graph(env, container.id, { fields: 'status_code' }))?.status_code;
      if (status !== 'IN_PROGRESS') break;
    }
    if (status !== 'FINISHED') throw fail(502, 'container_not_ready');
    const m = await graph(env, env.IG_ACCOUNT_ID + '/media_publish', null, { creation_id: container.id });
    if (!id(m?.id)) throw fail(502,'publication_unverified');
    const saved = await db.prepare("UPDATE ig_pilot_publications SET state='published', media_id=?, updated_at=CURRENT_TIMESTAMP WHERE slot=? AND state='prepared'").bind(m.id, slot).run();
    if (saved.meta.changes !== 1) throw fail(502, 'publication_not_recorded');
    stage = 'published';
    return send({ account, state:'published', permalink: await verifyPost(env, m.id) });
  } catch (e) {
    // A timeout or crash may happen after Meta accepted publication. Keep the lock.
    return send({ error: e?.code && typeof e.code === 'string' && /^[a-z_]+$/.test(e.code) ? e.code : 'pilot_failed', ...(stage ? { state: stage, verify_before_retry: true } : {}) }, e?.status >= 400 && e.status < 600 ? e.status : 500);
  }
}
