// Runs the real script/Code.gs once against a folder on disk (as Google Drive) and a pretend Instagram kept in
// world.json. Usage: node run_script.js <Code.gs> <drive dir> <world.json> <ISO time>. Never touches the network.
const fs = require('fs'), path = require('path'), vm = require('vm'), crypto = require('crypto');
const [gs, drive, worldFile, at] = process.argv.slice(2);
const world = JSON.parse(fs.readFileSync(worldFile));  // {containers, posts, calls, props, script: [answers to force]}
const NOW = Date.parse(at);
class FakeDate extends Date { constructor(...a) { super(...(a.length ? a : [NOW])); } static now() { return NOW; } }

const list = a => { let i = 0; return {hasNext: () => i < a.length, next: () => a[i++]}; };
const file = f => ({
  isTrashed: () => !fs.existsSync(f), getSize: () => fs.statSync(f).size, setTrashed: () => fs.unlinkSync(f),
  getId: () => path.basename(f), setSharing: a => { world.shared = {...world.shared, [path.basename(f)]: a}; },
  setContent: t => { fs.writeFileSync(f, t); if (world.die_after && t.includes(world.die_after)) { finish(); process.exit(3); } },
  getBlob: () => ({getBytes: () => fs.readFileSync(f), getDataAsString: () => fs.readFileSync(f, 'utf8')})});
const folder = d => ({getName: () => path.basename(d), getId: () => 'F1', isTrashed: () => false,
  getFilesByName: n => list(fs.existsSync(path.join(d, n)) ? [file(path.join(d, n))] : [])});

function meta(url, o) {
  const u = new URL(url), p = o.payload || {}, id = u.pathname.split('/').pop();
  if (world.key && !(o.headers.Authorization || '').endsWith(world.key)) return [400, {error: {code: 190, message: 'expired'}}];
  const forced = (world.script || []).findIndex(f => url.includes(f.url));
  if (forced >= 0) { const f = world.script.splice(forced, 1)[0]; if (!f.also) return [f.code, f.body]; }
  if (u.host === 'rupload.facebook.com') { world.containers[id].bytes = p.getBytes().length; return [200, {success: true}]; }
  if (id === 'content_publishing_limit') return [200, {data: [{quota_usage: world.used || 0, config: {quota_total: 50}}]}];
  if (id === 'media_publish') {
    const c = world.containers[p.creation_id]; c.status = 'PUBLISHED';
    world.posts.push({id: 'm' + (world.posts.length + 1), caption: c.caption, timestamp: new FakeDate().toISOString(), bytes: c.bytes});
    return [200, {id: world.posts.at(-1).id}];
  }
  if (id === 'media' && o.method === 'post') {
    const c = 'c' + (Object.keys(world.containers).length + 1);
    world.containers[c] = {...p, status: world.next_status || 'FINISHED'}; return [200, {id: c}];
  }
  if (id === 'media') return [200, {data: [...world.posts].reverse()}];
  if (id === 'insights') return [200, {data: [{name: 'views', values: [{value: 900}]}, {name: 'ig_reels_avg_watch_time', values: [{value: 21000}]}]}];
  if (world.containers[id]) return [200, {status_code: world.containers[id].status}];
  return [200, {permalink: `https://instagram.com/reel/${id}`, like_count: 5, comments_count: 1}];
}
const finish = () => fs.writeFileSync(worldFile, JSON.stringify(world));
const ctx = {
  Date: FakeDate, console,
  LockService: {getScriptLock: () => ({tryLock: () => true, releaseLock: () => {}})},
  DriveApp: {Access: {ANYONE_WITH_LINK: 'anyone', PRIVATE: 'private'}, Permission: {VIEW: 'view'}, getFolders: () => list(fs.readdirSync(drive).map(n => folder(path.join(drive, n))))},
  PropertiesService: {getScriptProperties: () => ({
    setProperty: (k, v) => { world.props[k] = v; }, getProperty: k => world.props[k] || null})},
  Utilities: {DigestAlgorithm: {SHA_256: 'sha256'},
    computeDigest: (_, s) => [...crypto.createHash('sha256').update(s).digest()].map(b => b > 127 ? b - 256 : b)},
  UrlFetchApp: {fetch: (url, o) => {
    if (url.includes(world.key)) throw new Error('the key must never be in an address');
    world.calls.push(`${o.method || 'get'} ${url.replace(/^https:\/\/[^/]+/, '').split('?')[0]}`);
    const [code, body] = meta(url, o);
    return {getResponseCode: () => code, getContentText: () => JSON.stringify(body)};
  }},
  YouTube: {Videos: {list: (_, q) => ({items: q.id.split(',').map(id => ({id, statistics: {viewCount: '460', likeCount: '7', commentCount: '2'}}))})}},
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(gs, 'utf8'), ctx);
let failed = '';
try { ctx.tick(); } catch (e) { failed = String(e.message); }
finish();
if (failed) { console.error(failed); process.exit(2); }
