/**
 * Posts Reels to Instagram and reads view counts while the laptop is off. Runs inside one of our own Google
 * accounts (Google Apps Script, free, no card), every 10 minutes, for every channel that has a folder there.
 *
 * Each channel has one Drive folder, "<channel> cloud posting":
 *   plan.json   written by the laptop only: pace, the queue in posting order, YouTube videos to count
 *   *.mp4       the finished Reels, uploaded by the laptop
 *   key.json    the Instagram key; moved into this script's private storage on first sight, then the laptop deletes it
 *   state.json  written by this script only: what happened to each Reel (the laptop makes the empty file, because its
 *               Drive access only shows it files it made itself)
 * The laptop never posts a Reel it has put in the queue, so one Reel can't go out twice.
 */
const FOLDER_ENDS = ' cloud posting';
const NEW_UPLOADS = 3;          // uploads per Reel when Meta answers ERROR or EXPIRED (nothing was posted)
const DROPPED_UPLOADS = 8;      // the same when Meta silently drops an upload (its known processing timeout)
const DROPPED_AFTER_MIN = 40;
const SONG_AFTER_MIN = 15;     // a Reel with a song that Meta hasn't finished by then goes without it
const REFUSALS = 4;             // refusals of one Reel before it is given up
const AGES = [['24h', 24], ['72h', 72], ['7d', 168]];

/** Run once by hand: Google asks for permission, then the 10-minute timer starts. */
function setup() {
  ScriptApp.getProjectTriggers().forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('tick').timeBased().everyMinutes(10).create();
  tick();
}

function tick() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(0)) return;  // the previous run is still busy
  try {
    const problems = [];
    const folders = DriveApp.getFolders();
    while (folders.hasNext()) {
      const folder = folders.next();
      if (folder.getName().endsWith(FOLDER_ENDS) && !folder.isTrashed()) runChannel_(folder, problems);
    }
    if (problems.length) throw new Error(problems.join(' | '));  // Google then emails the account's owner
  } finally {
    lock.releaseLock();
  }
}

function runChannel_(folder, problems) {
  const stateFile = only_(folder, 'state.json');
  const planFile = only_(folder, 'plan.json');
  if (!stateFile || !planFile) return;  // the laptop hasn't finished its first hand-over
  const state = JSON.parse(text_(stateFile));  // unreadable: stop here, never guess what was posted
  const plan = JSON.parse(text_(planFile));
  state.items = state.items || {};
  state.youtube = state.youtube || {};
  state.ran_at = iso_();
  state.problem = '';
  const save = () => stateFile.setContent(JSON.stringify(state));
  try {
    const key = readKey_(folder, state);
    if (key) {
      const ig = instagram_(plan.api, key);
      post_(folder, plan, state, ig, save);
      countInstagram_(state, ig);
    }
    countYouTube_(plan, state);
  } catch (e) {
    state.problem = String(e.message || e).slice(0, 500);
    problems.push(`${folder.getName()}: ${state.problem}`);
  }
  save();
}

// ------------------------------------------------------------------------------------------------ posting
function post_(folder, plan, state, ig, save) {
  for (const it of plan.queue) {
    const s = state.items[it.id];
    if (s && !['published', 'failed'].includes(s.state)) advance_(folder, plan, it, s, ig, save);
  }
  if (!due_(plan, state, ig)) return;
  const next = plan.queue.find(it => !state.items[it.id]);
  if (!next) return;
  const s = state.items[next.id] = {state: 'start', started_at: iso_(), uploads: 0, refusals: 0, error: ''};
  save();  // before the first call to Meta: from here on the laptop knows this Reel is ours
  advance_(folder, plan, next, s, ig, save);
}

/**
 * With posting times (slots_utc): one Reel per time, within Meta's own 24 h limit. A time missed because nothing could
 * run is not made up for later. Without: our own pace, then what Meta itself counted in 24 h (so posts made by the
 * laptop or by hand count too).
 */
function due_(plan, state, ig) {
  const starts = Object.values(state.items).filter(s => s.state !== 'failed').map(s => Date.parse(s.started_at));
  if (state.last_post_at) starts.push(Date.parse(state.last_post_at));
  const slots = plan.slots_utc || [];
  if (slots.length) {
    const latest = Math.max(...slots.map(lastTime_));
    if (starts.some(t => t >= latest)) return false;
  } else {
    if (starts.some(t => Date.now() - t < plan.min_gap_h * 3600e3)) return false;
    if (starts.filter(t => Date.now() - t < 24 * 3600e3).length >= plan.per_day) return false;
  }
  const q = (ig.get(`${ig.user}/content_publishing_limit`, {fields: 'quota_usage,config'}).data || [{}])[0];
  const meta = (q.config || {}).quota_total || plan.per_day;
  return (q.quota_usage || 0) < (slots.length ? meta : Math.min(plan.per_day, meta));
}

/** The last moment it was this time of day ('23:00', UTC). */
function lastTime_(hhmm) {
  const today = Date.parse(`${new Date().toISOString().slice(0, 10)}T${hhmm}:00Z`);
  return today <= Date.now() ? today : today - 24 * 3600e3;
}

/** start -> processing -> publishing -> published. Each result is saved before the next step. */
function advance_(folder, plan, it, s, ig, save) {
  const to = (state, more) => { Object.assign(s, {state, changed_at: iso_()}, more); save(); };
  try {
    if (s.state === 'start') {  // also after a run that died here: an upload that isn't published shows nowhere
      const video = only_(folder, it.video);
      if (!video || video.getSize() !== it.bytes) return to('failed', {error: `${it.video} is missing or incomplete in Drive`});
      const params = {media_type: 'REELS', upload_type: 'resumable', caption: it.caption, share_to_feed: 'true'};
      if (plan.ai_label) params.is_ai_generated = 'true';
      if (it.song && !s.no_song) {  // Instagram adds a song only to a Reel it fetches from a link itself
        delete params.upload_type;
        params.audio_configuration = JSON.stringify(it.song);
        try {
          video.setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW);
          params.video_url = `https://drive.usercontent.google.com/download?id=${video.getId()}&export=download&confirm=t`;
          return to('processing', {container: ig.post(`${ig.user}/media`, params).id, dropped: false, song: it.song.audio_id});
        } catch (e) {
          if (e.signin) throw e;
          private_(video);
          return to('start', {no_song: String(e.message || e).slice(0, 300)});  // the next run sends it without the song
        }
      }
      const container = ig.post(`${ig.user}/media`, params).id;
      const dropped = ig.send(container, video);
      return to('processing', {container, dropped, uploads: s.uploads + 1});  // the next run looks at the result
    }
    if (s.state === 'processing') {
      const st = ig.get(s.container, {fields: 'status_code,status'});
      const waiting = !['FINISHED', 'PUBLISHED'].includes(st.status_code);
      if (s.song && waiting && (st.status_code !== 'IN_PROGRESS' || Date.now() - Date.parse(s.changed_at) > SONG_AFTER_MIN * 60e3)) {
        const video = only_(folder, it.video);
        if (video) private_(video);
        return to('start', {song: '', no_song: `Meta status ${st.status_code}: ${st.status || ''}`});
      }
      if (st.status_code === 'ERROR' || st.status_code === 'EXPIRED') {
        return to(s.uploads >= NEW_UPLOADS ? 'failed' : 'start', {error: `Meta status ${st.status_code}: ${st.status || ''}`});
      }
      if (st.status_code !== 'FINISHED' && st.status_code !== 'PUBLISHED') {
        const waited = (Date.now() - Date.parse(s.changed_at)) / 60e3;
        if (s.dropped && waited > DROPPED_AFTER_MIN) {
          to(s.uploads >= DROPPED_UPLOADS ? 'failed' : 'start', {error: 'Meta dropped the upload'});
        }
        return;
      }
      to('publishing');
    }
    if (s.state === 'publishing') {
      const code = ig.get(s.container, {fields: 'status_code'}).status_code;
      const id = code === 'PUBLISHED' ? findPost_(ig, it, s)  // published by a run that died before saving it
        : ig.post(`${ig.user}/media_publish`, {creation_id: s.container}).id;
      to('published', {media_id: id, published_at: iso_(), error: ''});
      if (id) s.url = ig.get(id, {fields: 'permalink'}).permalink || '';
      const video = only_(folder, it.video);
      if (video) {
        if (s.song) private_(video);
        video.setTrashed(true);
      }
    }
  } catch (e) {
    if (e.signin) throw e;
    s.error = String(e.message || e).slice(0, 300);
    // an outage costs the Reel nothing; a refusal does. A published Reel is never moved back.
    if (e.refused && s.state !== 'published' && ++s.refusals >= REFUSALS) s.state = 'failed';
    save();
  }
}

/** Takes back the link a Reel with a song was fetched from. */
function private_(file) {
  try { file.setSharing(DriveApp.Access.PRIVATE, DriveApp.Permission.VIEW); } catch (e) { console.log(`link stays: ${e.message}`); }
}

function findPost_(ig, it, s) {
  const recent = ig.get(`${ig.user}/media`, {fields: 'id,caption,timestamp', limit: 10}).data || [];
  const hit = recent.find(m => m.caption === it.caption && Date.parse(m.timestamp) >= Date.parse(s.started_at) - 60e3);
  return hit ? hit.id : '';
}

// ------------------------------------------------------------------------------------------------ numbers
/** The snapshot due now, or null. A window missed stays empty: later numbers must not pass as earlier ones. */
function age_(publishedAt, have) {
  const hours = (Date.now() - Date.parse(publishedAt)) / 3600e3;
  const due = AGES.filter(a => hours >= a[1]).pop();
  return due && !have[due[0]] && hours < 24 * 14 ? {name: due[0], hours: Math.round(hours * 10) / 10} : null;
}

function countInstagram_(state, ig) {
  for (const s of Object.values(state.items)) {
    const age = s.state === 'published' && s.media_id && age_(s.published_at, s.metrics || {});
    if (!age) continue;
    const names = {views: 'views', reach: 'reach', saved: 'saved', shares: 'shares', ig_reels_avg_watch_time: 'avg_watch_ms'};
    try {
      const c = ig.get(s.media_id, {fields: 'like_count,comments_count'});
      const got = {hours: age.hours, likes: c.like_count, comments: c.comments_count};
      const ins = ig.get(`${s.media_id}/insights`, {metric: Object.keys(names).join(',')});
      for (const m of ins.data || []) got[names[m.name]] = ((m.values || [{}])[0] || {}).value;
      s.metrics = Object.assign(s.metrics || {}, {[age.name]: got});
      s.count_error = '';
    } catch (e) {  // one Reel Meta won't count (deleted, say) must not stop the others; the next run asks again
      if (e.signin) throw e;
      s.count_error = String(e.message || e).slice(0, 300);
    }
  }
}

function countYouTube_(plan, state) {
  const due = {};
  for (const v of plan.youtube) {
    const age = age_(v.at, state.youtube[v.id] || {});
    if (age) due[v.id] = age;
  }
  const ids = Object.keys(due);
  for (let i = 0; i < ids.length; i += 50) {
    for (const v of YouTube.Videos.list('statistics', {id: ids.slice(i, i + 50).join(',')}).items || []) {
      const st = v.statistics, age = due[v.id];
      state.youtube[v.id] = Object.assign(state.youtube[v.id] || {}, {[age.name]: {
        hours: age.hours, views: Number(st.viewCount || 0), likes: Number(st.likeCount || 0), comments: Number(st.commentCount || 0)}});
    }
  }
}

// ------------------------------------------------------------------------------------------------ Meta
function instagram_(api, key) {
  const graph = `https://graph.facebook.com/${api}/`;
  const call = (url, options) => {
    // the key travels in a header, so an address in an error message or a log never holds it
    const r = UrlFetchApp.fetch(url, Object.assign({muteHttpExceptions: true}, options));
    const code = r.getResponseCode(), body = r.getContentText();
    if (code < 400) return JSON.parse(body);
    const e = new Error(`HTTP ${code} ${body.slice(0, 300)}`);
    let meta = {};
    try { meta = JSON.parse(body).error || {}; } catch (_) { /* not JSON: judged by its HTTP code alone */ }
    if (meta.code === 190) { e.signin = true; e.message = 'Instagram sign-in ended: ' + e.message; }
    // Meta's rate limits (4, 17, 32, 613) and is_transient answers come as 4xx but aren't the Reel's fault
    e.refused = code < 500 && code !== 429 && !meta.is_transient && ![1, 2, 4, 17, 32, 613].includes(meta.code);
    throw e;
  };
  const auth = {Authorization: `Bearer ${key.token}`};
  return {
    user: key.user,
    get: (path, params) => call(graph + path + '?' + Object.keys(params)
      .map(k => `${k}=${encodeURIComponent(params[k])}`).join('&'), {headers: auth}),
    post: (path, params) => call(graph + path, {method: 'post', payload: params, headers: auth}),
    /** Sends the file. True when Meta says its processing failed: it often finishes anyway, its status decides. */
    send: (container, file) => {
      try {
        call(`https://rupload.facebook.com/ig-api-upload/${api}/${container}`, {
          method: 'post', payload: file.getBlob(), contentType: 'application/octet-stream',
          headers: {Authorization: `OAuth ${key.token}`, offset: '0', file_size: String(file.getSize())}});
        return false;
      } catch (e) {
        if (String(e.message).includes('ProcessingFailedError')) return true;
        throw e;
      }
    },
  };
}

// ------------------------------------------------------------------------------------------------ Drive, key, time
/** The one file with this name, or null. Two would mean two versions of the truth, so that stops the run. */
function only_(folder, name) {
  const files = folder.getFilesByName(name), got = [];
  while (files.hasNext()) {
    const f = files.next();
    if (!f.isTrashed()) got.push(f);
  }
  if (got.length > 1) throw new Error(`${got.length} files named ${name} in ${folder.getName()}`);
  return got[0] || null;
}

function text_(file) { return file.getBlob().getDataAsString('UTF-8'); }

function readKey_(folder, state) {
  const store = PropertiesService.getScriptProperties(), name = `key_${folder.getId()}`;
  const file = only_(folder, 'key.json');
  if (file) store.setProperty(name, text_(file));
  const saved = store.getProperty(name);
  if (!saved) return null;
  const key = JSON.parse(saved);
  // tells the laptop which key arrived, without showing it; the laptop then deletes key.json for good
  state.key = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, `${key.user}:${key.token}`)
    .slice(0, 6).map(b => ((b + 256) % 256).toString(16).padStart(2, '0')).join('');
  return key;
}

function iso_() { return new Date().toISOString().replace(/\.\d+Z$/, 'Z'); }
