// AI WORKS: single-account, single-post pilot. Never returns tokens.
const account = 'shoppingpick.daily';
// One item for the V1 three-day verification. Earlier pilots are not executable here.
const slot = 'shoppingpick-daily:bathroom-baskets:1';
const caption = '욕실 선반이 자꾸 어질러진다면, 물건을 쓰는 빈도로 나눠보세요.\n\n① 매일 쓰는 것: 꺼내고 돌려놓기 쉬운 자리에.\n② 여분: 뜯지 않은 것만 한 칸에 모으기.\n③ 가끔 쓰는 것: 별도 바구니에 두고 찾기 쉽게 표시하기.\n\n새 수납함을 사기 전에 집에 있는 바구니로 먼저 배치를 바꿔보세요.\n\n#쇼핑발견 #욕실정리 #정리수납';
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
async function quota(env) {
  try {
    const r = (await graph(env, env.IG_ACCOUNT_ID + '/content_publishing_limit', { fields:'quota_usage,config' }))?.data?.[0];
    const vals = [r?.quota_usage,r?.config?.quota_total,r?.config?.quota_duration];
    return vals.every(n=>Number.isInteger(n)&&n>=0)
      ? {used:vals[0], limit:vals[1], window_seconds:vals[2]} : null;
  } catch { return null; }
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
    if (request.method === 'GET') return send({ account, state: row?.state || 'ready', job: 'bathroom-baskets-v1', quota: await quota(env) });
    if (request.headers.get('X-AI-Works-Publish') !== 'bathroom-baskets-v1') throw fail(400, 'explicit_test_confirmation_required');
    if (row) throw fail(409, 'attempt_exists_do_not_retry');
    const at = Date.parse(env.IG_PILOT_RUN_AT || '');
    if (!Number.isFinite(at) || Date.now() < at || Date.now() > at + 30 * 60 * 1000) throw fail(409, 'outside_scheduled_window');
    if (env.IG_PILOT_PUBLISH !== 'yes') throw fail(409, 'publishing_disabled');
    const image = new URL(env.IG_PILOT_IMAGE_URL || 'https://invalid.invalid');
    // Media is a single known JPEG from this deployment, not user-supplied request data.
    if (image.origin !== new URL(request.url).origin || image.pathname !== '/ig-pilot/bathroom-baskets.jpg' ||
        image.protocol !== 'https:' || image.search || image.hash || image.username || image.password) throw fail(503, 'pilot_image_not_configured');
    const hit = (await graph(env, env.IG_ACCOUNT_ID + '/media', {fields:'caption',limit:'20'}))?.data;
    if (!Array.isArray(hit)) throw fail(502,'duplicate_check_unavailable');
    if (hit.some(r=>typeof r.caption==='string'&&r.caption.normalize('NFC').trim()===caption.normalize('NFC').trim())) throw fail(409,'matching_post_already_exists');
    const q = await quota(env);
    if (q && q.used>=q.limit) throw fail(409,'account_quota_reached');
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
