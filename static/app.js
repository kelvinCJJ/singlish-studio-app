'use strict';
const $ = s => document.querySelector(s);
const icons = {
 plus:'<path d="M12 5v14M5 12h14"/>', chevron:'<path d="m8 10 4 4 4-4"/>',
 shield:'<path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6z"/><path d="m8 12 3 3 5-6"/>',
 download:'<path d="M12 3v12m-5-5 5 5 5-5M5 16v4h14v-4"/>',
 menu:'<path d="M4 6h16M4 12h16M4 18h16"/>', users:'<circle cx="9" cy="8" r="3"/><path d="M3 20v-3a6 6 0 0 1 12 0v3m2-16a3 3 0 0 1 0 6m1 4a5 5 0 0 1 3 5"/>',
 search:'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',
 cursor:'<path d="m5 3 14 10-7 1-3 6z"/>', close:'<path d="m6 6 12 12M6 18 18 6"/>',
 audio:'<path d="M3 10v4m4-8v12m5-16v20m5-17v14m4-10v4"/>',
 headphones:'<path d="M4 15v-4a8 8 0 0 1 16 0v4M4 13H2v7h5v-7zm16 0h2v7h-5v-7z"/>',
 play:'<path d="m9 5 11 7-11 7z"/>', pause:'<path d="M8 5v14M16 5v14"/>',
 rewind:'<path d="M4 10a8 8 0 1 1 1 8M4 4v6h6"/><path d="M14 8h-4v4h3v4h-4"/>',
 forward:'<path d="M20 10a8 8 0 1 0-1 8m1-14v6h-6"/><path d="M14 8h-4v4h3v4h-4"/>',
 volume:'<path d="m11 4-6 5H2v6h3l6 5zm4 4a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14"/>',
 muted:'<path d="m11 4-6 5H2v6h3l6 5zm5 5 6 6m-6 0 6-6"/>',
 edit:'<path d="m15 4 5 5M3 21l5-1L21 7l-5-5L3 15z"/>',
 check:'<path d="m5 12 4 4L19 6"/>', folder:'<path d="M3 5h6l2 3h10v12H3z"/>'
};
function icon(name){return `<svg viewBox="0 0 24 24" aria-hidden="true">${icons[name]||icons.audio}</svg>`;}
function paintIcons(root=document){root.querySelectorAll('[data-icon]').forEach(e=>e.innerHTML=icon(e.dataset.icon));}
paintIcons();
const escapeHTML = value => String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const palette=[['#28796a','#e3eee6'],['#8b4d83','#f0e5ec'],['#446bb1','#e5eaf3'],['#916323','#f2eadb'],['#a34739','#f6e7df'],['#52633d','#e8edde'],['#3d7188','#e4edf1'],['#795648','#eee6df']];
const audio=$('#audio');
let state={library:[],sources:[],session:null,query:'',reviewOnly:false,speakerFilter:null,editing:null,endAt:null,activeWord:null,activeTurn:null,poll:null,uploading:false};
let toastTimer;
function toast(message,error=false){const el=$('#toast');el.textContent=message;el.classList.toggle('error',error);el.hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.hidden=true,error?7000:3500);}
async function api(path,options={}){const response=await fetch(path,{...options,headers:{...(options.body instanceof FormData?{}:{'Content-Type':'application/json'}),...options.headers}});if(!response.ok){let message;try{const b=await response.json();message=typeof b.detail==='string'?b.detail:JSON.stringify(b.detail);}catch{message=`Request failed (${response.status})`;}throw new Error(message);}return response.json();}
const time=value=>{value=Math.max(0,Math.floor(value||0));const h=Math.floor(value/3600),m=Math.floor(value%3600/60),s=value%60;return `${h?`${h}:`:''}${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;};
const readableDuration=value=>value>=60?`${Math.floor(value/60)}m ${Math.floor(value%60)}s`:`${Math.round(value)}s`;
function color(key){const keys=Object.keys(state.session?.speakers||{});const i=keys.indexOf(key);return key==='unassigned'?['#58646b','#e9ece9']:palette[Math.max(0,i)%palette.length];}
function speakerStyle(key){const c=color(key);return `--speaker:${c[0]};--speaker-soft:${c[1]}`;}
function speakerName(key){return state.session?.speakers[key]||'Unassigned';}
function initials(name){if(/^Speaker \d+$/.test(name))return name.split(' ')[1].padStart(2,'0');return name.split(/\s+/).slice(0,2).map(x=>x[0]).join('').toUpperCase();}
function clipRange(){const s=state.session;return [s?.clip_start||0,(s?.clip_start||0)+(s?.clip_duration||audio.duration||1)];}
async function refreshLibrary(){const data=await api('/api/library');state.library=data.sessions;state.sources=data.sources;renderLibrary();clearTimeout(state.libraryTimer);if(data.sessions.some(s=>['processing','queued'].includes(s.status)))state.libraryTimer=setTimeout(()=>refreshLibrary().catch(()=>{}),4000);}
function renderLibrary(){
 $('#recordingCount').textContent=state.library.length;
 $('#sessionList').innerHTML=state.library.map(s=>`<button class="session-link ${s.id===state.session?.id?'active':''}" data-session="${s.id}"><span class="name">${escapeHTML(s.title)}</span><span class="date"><i class="small-status ${s.status}"></i>${s.status==='ready'?(s.sample?'Excerpt ready':'Ready to review'):s.status==='processing'?'Processing locally':s.status==='queued'?'Waiting in queue':s.status==='error'?'Needs attention':'Not yet transcribed'}</span></button>`).join('')||'<p style="font-size:12px;padding:10px;line-height:1.8;color:#bfcecd">Your recordings will appear here.</p>';
 $('#sourceList').innerHTML=state.sources.map(s=>`<button class="source-link" data-source="${s.key}">${escapeHTML(s.name)}</button>`).join('')||'<p class="source-link">No recordings found in the meeting folder.</p>';
}
async function selectSession(id){
 clearTimeout(state.poll);audio.pause();state.endAt=null;state.activeTurn=null;state.activeWord=null;state.query='';state.reviewOnly=false;state.speakerFilter=null;state.editing=null;$('#searchInput').value='';
 state.session=await api(`/api/sessions/${id}`);localStorage.setItem('singlish-session',id);
 audio.src=`/api/sessions/${id}/audio`;audio.load();audio.addEventListener('loadedmetadata',()=>{audio.currentTime=state.session.clip_start||0;updatePlayback();},{once:true});
 $('#library').classList.remove('open');renderAll();renderLibrary();pollIfNeeded();
}
function renderAll(){
 const s=state.session;if(!s)return;
 $('#recordingTitle').textContent=s.title;
 $('#engineModel').textContent=(s.models?.asr?s.models.asr==='openai/whisper-large-v3-turbo':s.language_mode!=='singlish')?'Whisper Large v3 Turbo · Multilingual':'Whisper Small · Singlish';
 const count=Object.keys(s.speakers).filter(k=>k!=='unassigned').length;
 $('#recordingMeta').innerHTML=`<span>${escapeHTML(s.filename)}</span>${s.clip_duration?`<i class="meta-separator"></i><span>${readableDuration(s.clip_duration)} ${s.sample?'excerpt':'recording'}</span>`:''}${count?`<i class="meta-separator"></i><span>${count} speakers</span>`:''}<span class="meta-tag">${icon('shield')} Local audio</span>`;
 $('#timeline').hidden=!s.waveform?.length;$('#transcriptIntro').hidden=s.status!=='ready';
 renderProcess();renderTranscript();renderSpeakers();drawWaveform();renderLanes();
 $('#playButton').disabled=s.status==='new';$('.export-menu').hidden=s.status!=='ready';
}
function languageControl(mode){return `<label class="language-choice" for="languageMode">Transcription language <select id="languageMode"><option value="multilingual" ${mode==='multilingual'?'selected':''}>English + Chinese (auto)</option><option value="singlish" ${mode==='singlish'?'selected':''}>Singlish / English</option></select></label>`;}
function renderProcess(){
 const s=state.session,el=$('#processArea');const mode=s.language_mode||(s.models?.asr?.includes('whisper-small-singlish')?'singlish':'multilingual');
 if(s.status==='ready'){
  el.innerHTML=s.sample?`<div class="sample-notice"><span>This is a ${readableDuration(s.clip_duration)} test excerpt, ${time(s.clip_start)}–${time(s.clip_start+s.clip_duration)} of the original recording.</span><button id="processFull">Transcribe full recording ${icon('forward')}</button></div>`:'';
  if($('#processFull'))$('#processFull').onclick=()=>startProcess(false);
  el.insertAdjacentHTML('beforeend',`<div class="transcription-options">${languageControl(mode)}<button class="button" id="newTranscription">Retranscribe</button><span>${s.sample?'Keeps this excerpt as a separate version.':'Creates a new version and keeps speaker names.'}</span></div>`);$('#newTranscription').onclick=()=>startProcess(false);
 }else if(['processing','queued'].includes(s.status)){
  el.innerHTML=`<div class="process-box"><div class="process-copy"><h2>${escapeHTML(s.message)}</h2><p>${s.status==='queued'?'This recording will start automatically after earlier recordings finish.':'Processing on your Mac. You can leave this tab open.'}</p><progress max="1" value="${s.progress||0}" aria-label="Transcription progress"></progress></div><a class="button subtle" href="/api/sessions/${s.id}/log" target="_blank" rel="noopener">View job log</a></div>`;
 }else{
  el.innerHTML=`<div class="process-box ${s.status==='error'?'error':''}"><div class="process-copy"><h2>${s.status==='error'?'The recording needs another try':'Ready to hear who said what?'}</h2><p>${s.status==='error'?escapeHTML(s.message):'Try a short excerpt first, or transcribe the full recording using the language setting below.'}</p><div class="process-controls">${languageControl(mode)}<label for="sampleStart">Excerpt starts at (seconds)</label><input id="sampleStart" type="number" min="0" value="0"><label for="sampleLength">Length</label><input id="sampleLength" type="number" min="10" max="600" value="90"><span>seconds</span></div></div><div class="process-actions"><button class="button" id="processSample">Try excerpt</button><button class="button primary" id="processFull">Transcribe full recording</button></div></div>`;
  $('#processSample').onclick=()=>startProcess(true);$('#processFull').onclick=()=>startProcess(false);
 }
}
async function startProcess(sample){
 if(!state.session)return;
 if(state.session.status==='ready'&&!confirm('Create a new transcription run? Your current transcript, names and edits will stay in the library.'))return;
 const languageMode=$('#languageMode')?.value||state.session.language_mode||'multilingual';
 const start=sample?Number($('#sampleStart')?.value||0):0;
 const duration=sample?Number($('#sampleLength')?.value||90):null;
 if(!Number.isFinite(start)||start<0||(sample&&(!Number.isFinite(duration)||duration<10||duration>600))){toast('Choose a non-negative start and an excerpt length between 10 and 600 seconds.',true);return;}
 try{
  // Ready transcripts are cloned before processing, preserving manual corrections.
  if(state.session.status==='ready'){
   const next=await api(`/api/sessions/${state.session.id}/duplicate`,{method:'POST'});
   await refreshLibrary();await selectSession(next.id);
  }
  state.session=await api(`/api/sessions/${state.session.id}/process`,{method:'POST',body:JSON.stringify({start,duration,language_mode:languageMode})});
  renderAll();pollIfNeeded();
 }catch(e){toast(e.message,true);}
}
function pollIfNeeded(){
 if(!['processing','queued'].includes(state.session?.status))return;
 clearTimeout(state.poll);const id=state.session.id;
 state.poll=setTimeout(async()=>{try{const s=await api(`/api/sessions/${id}`);if(state.session?.id!==id)return;state.session=s;renderProcess();if(!['processing','queued'].includes(s.status)){renderAll();if(s.status==='ready'){audio.currentTime=s.clip_start||0;state.endAt=null;updatePlayback();}await refreshLibrary();toast(s.status==='ready'?'Your transcript is ready to review.':s.message,s.status==='error');}else pollIfNeeded();}catch(e){toast(`Could not check progress: ${e.message}`,true);pollIfNeeded();}},2200);
}
function highlighted(text){const q=state.query.trim();if(!q)return escapeHTML(text);const escaped=q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');return String(text).split(new RegExp(`(${escaped})`,'gi')).map(part=>part.toLowerCase()===q.toLowerCase()?`<mark>${escapeHTML(part)}</mark>`:escapeHTML(part)).join('');}
function renderTranscript(){
 const s=state.session;if(!s)return;
 $('#allTab').classList.toggle('active',!state.reviewOnly);$('#reviewTab').classList.toggle('active',state.reviewOnly);
 $('#reviewCount').textContent=s.segments.filter(t=>t.review).length;
 const filter=$('#activeFilter');filter.hidden=!state.speakerFilter;
 if(state.speakerFilter){filter.innerHTML=`<span>Showing ${escapeHTML(speakerName(state.speakerFilter))}</span><button id="clearFilter">Show everyone</button>`;$('#clearFilter').onclick=()=>{state.speakerFilter=null;renderTranscript();};}
 let segments=s.segments.filter(t=>(!state.reviewOnly||t.review)&&(!state.speakerFilter||t.speaker===state.speakerFilter)&&(!state.query||(t.edited_text??t.text).toLowerCase().includes(state.query.toLowerCase())));
 if(!s.segments.length){$('#transcript').innerHTML=s.status==='new'?`<div class="empty-state">${icon('audio')}<h2>The conversation starts here.</h2><p>Run transcription above. Once it’s ready, click a word to listen and identify each voice.</p></div>`:["processing","queued"].includes(s.status)?`<div class="empty-state">${icon('headphones')}<h2>Listening to your meeting.</h2><p>The transcript will appear here once both local models finish.</p></div>`:`<div class="empty-state"><h2>No transcript yet.</h2><p>Try processing again, or check the job log for details.</p></div>`;return;}
 if(!segments.length){$('#transcript').innerHTML=`<div class="empty-state">${icon('check')}<h2>${state.reviewOnly?'All clear in this view.':'No matching passages.'}</h2><p>${state.reviewOnly?'No passages here are flagged for a listen. You can still review the full transcript.':'Try another search or clear the speaker filter.'}</p><button class="button" id="clearViews">Show full transcript</button></div>`;$('#clearViews').onclick=()=>{state.reviewOnly=false;state.query='';state.speakerFilter=null;$('#searchInput').value='';renderTranscript();};return;}
 $('#transcript').innerHTML=segments.map(t=>{
  const isEdited=t.edited_text!==undefined;
  const text=isEdited?`<button class="edited-passage" data-play-turn="${t.id}" aria-label="Play edited passage at ${time(t.start)}">${highlighted(t.edited_text)}</button>`:t.words.map((w,i)=>`<button class="word" data-word="${t.id}:${i}" aria-label="Play ${escapeHTML(w.text.trim())} at ${time(w.start)}">${highlighted(w.text)}</button>`).join('');
  return `<article class="passage ${state.activeTurn===t.id?'playing':''}" id="${t.id}" style="${speakerStyle(t.speaker)}"><div class="passage-time"><button class="time-label" data-seek="${t.start}" aria-label="Play from ${time(t.start)}">${time(t.start)}</button><button class="icon-button" data-play-turn="${t.id}" aria-label="Play passage at ${time(t.start)}">${icon('play')}</button></div><div class="passage-content"><div class="passage-header"><span class="speaker-dot"></span><button class="speaker-name" data-filter="${escapeHTML(t.speaker)}">${escapeHTML(speakerName(t.speaker))}</button>${t.review?'<span class="review-flag">Needs a listen</span>':''}${isEdited?'<span class="edited-label">Edited</span>':''}<button class="edit-button" data-edit="${t.id}">${icon('edit')} Edit</button></div><div class="passage-text">${text}</div>${state.editing===t.id?editorHTML(t):''}</div></article>`;
 }).join('');
}
function editorHTML(t){return `<form class="segment-editor" data-edit-form="${t.id}"><label class="sr-only" for="edit-${t.id}">Correct transcript text</label><textarea id="edit-${t.id}" name="text">${escapeHTML(t.edited_text??t.text.trim())}</textarea><div class="editor-bottom"><label>Speaker <select name="speaker">${Object.entries(state.session.speakers).map(([id,name])=>`<option value="${escapeHTML(id)}" ${id===t.speaker?'selected':''}>${escapeHTML(name)}</option>`).join('')}</select></label><label><input type="checkbox" name="reviewed" checked> Reviewed</label><div class="editor-actions"><button type="button" class="button" data-cancel-edit>Cancel</button><button class="button primary" type="submit">Save correction</button></div></div></form>`;}
function sampleFor(key){
 const s=state.session;
 const candidates=(s.speaker_turns||[]).filter(t=>t.speaker===key);
 const clean=candidates.filter(t=>!s.speaker_turns.some(o=>o.speaker!==key&&o.start<t.end&&o.end>t.start));
 const best=[...(clean.length?clean:candidates)].sort((a,b)=>(b.end-b.start)-(a.end-a.start))[0];
 if(best)return {start:best.start+.05,end:Math.min(best.end,best.start+8)};
 return s.segments.find(t=>t.speaker===key);
}
function renderSpeakers(){
 const s=state.session;if(!s)return;
 $('#speakerList').innerHTML=Object.entries(s.speakers).map(([key,name])=>{
  const passages=s.segments.filter(t=>t.speaker===key);const speaking=(s.speaker_turns||[]).filter(t=>t.speaker===key).reduce((n,t)=>n+t.end-t.start,0);
  return `<section class="speaker-profile" style="${speakerStyle(key)}"><div class="profile-head"><div class="speaker-avatar" data-avatar="${escapeHTML(key)}">${initials(name)}</div><div class="profile-info"><input class="speaker-input" value="${escapeHTML(name)}" data-speaker-name="${escapeHTML(key)}" aria-label="Name ${escapeHTML(name)}" maxlength="80"><span class="speaker-duration">${passages.length} passages · ${readableDuration(speaking)} speaking</span></div><button class="icon-button" data-focus-name="${escapeHTML(key)}" aria-label="Rename ${escapeHTML(name)}">${icon('edit')}</button></div><div class="profile-actions"><button class="sample-button" data-sample="${escapeHTML(key)}">${icon('play')} Hear a sample</button><button class="filter-button" data-filter="${escapeHTML(key)}">Show passages</button></div></section>`;
 }).join('')||'<p class="people-help">Speakers will appear here after diarization.</p>';
}
async function renameSpeaker(input){const key=input.dataset.speakerName,name=input.value.trim(),old=state.session.speakers[key];if(name===old)return;if(!name){input.value=old;return;}$('#saveStatus').textContent='Saving name…';try{state.session=await api(`/api/sessions/${state.session.id}/speakers/${encodeURIComponent(key)}`,{method:'PATCH',body:JSON.stringify({name})});renderTranscript();renderSpeakers();$('#saveStatus').textContent='Saved on this Mac';updatePlayback();toast(`${name} now labels every matching passage.`);}catch(e){input.value=old;$('#saveStatus').textContent='Name not saved';toast(e.message,true);}}
async function playAt(start,end=null){
 if(!state.session)return;state.endAt=end;try{if(audio.readyState===0)await new Promise((resolve,reject)=>{audio.addEventListener('loadedmetadata',resolve,{once:true});audio.addEventListener('error',reject,{once:true});});audio.currentTime=Math.max(0,start);await audio.play();updatePlayback();}catch(e){toast('Could not play this recording. Check that the original file is still available.',true);}
}
function playTurn(id){const turn=state.session.segments.find(t=>t.id===id);if(turn)playAt(turn.start,turn.end+.18);}
function updatePlayback(){
 const s=state.session;if(!s)return;const [start,end]=clipRange();const now=audio.currentTime||0;
 $('#currentTime').textContent=time(now);$('#totalTime').textContent=time(Number.isFinite(audio.duration)?audio.duration:end);
 $('#playerSeek').max=Number.isFinite(audio.duration)?audio.duration:end;$('#playerSeek').value=now;
 $('#waveSeek').min=start;$('#waveSeek').max=end;$('#waveSeek').value=Math.max(start,Math.min(end,now));
 $('#playButton').innerHTML=icon(audio.paused?'play':'pause');$('#playButton').setAttribute('aria-label',audio.paused?'Play recording':'Pause recording');
 if(state.endAt!==null&&now>=state.endAt){audio.pause();state.endAt=null;}
 const turn=s.segments.find(t=>t.start<=now&&t.end>=now);
 const previous=state.activeTurn;
 if(turn?.id!==state.activeTurn){document.querySelectorAll('.passage.playing').forEach(e=>e.classList.remove('playing'));state.activeTurn=turn?.id||null;const el=turn?document.getElementById(turn.id):null;el?.classList.add('playing');if(el&&$('#followAudio').checked&&!audio.paused)el.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});}
 document.querySelectorAll('.word.current').forEach(e=>e.classList.remove('current'));
 if(turn){const index=turn.words.findIndex(w=>w.start<=now&&w.end>=now);if(index>=0)document.querySelector(`[data-word="${turn.id}:${index}"]`)?.classList.add('current');$('#playingName').textContent=speakerName(turn.speaker);$('#playingName').style.color=color(turn.speaker)[0];$('#playingDetail').textContent=audio.paused?'Paused · click a word to resume':'Listening to the recording';}
 else{$('#playingName').textContent=audio.paused?'Ready when you are':'Playing recording';$('#playingName').style.color='';$('#playingDetail').textContent=s.sample&&now>=start&&now<=end?'Reviewing the test excerpt':'Original recording';}
 drawWaveform();
}
function drawWaveform(){
 const s=state.session,canvas=$('#waveform');if(!s?.waveform?.length||$('#timeline').hidden)return;
 const width=canvas.clientWidth,height=66,ratio=window.devicePixelRatio||1;
 if(canvas.width!==Math.round(width*ratio)||canvas.height!==height*ratio){canvas.width=Math.round(width*ratio);canvas.height=height*ratio;}
 const ctx=canvas.getContext('2d');ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,width,height);
 const [start,end]=clipRange(),current=(audio.currentTime-start)/(end-start);const count=Math.floor(width/4);
 for(let i=0;i<count;i++){const a=Math.floor(i/count*s.waveform.length),b=Math.max(a+1,Math.floor((i+1)/count*s.waveform.length));let peak=0;for(let j=a;j<b;j++)peak=Math.max(peak,s.waveform[j]||0);const amplitude=Math.max(2,Math.sqrt(peak)*43);ctx.fillStyle=i/count<=current?'#b64530':'#9aaba3';ctx.fillRect(i*4,33-amplitude/2,2,amplitude);}
 if(current>=0&&current<=1){ctx.fillStyle='#b64530';ctx.fillRect(current*width,6,1,54);}
}
function renderLanes(){const s=state.session;if(!s)return;const [start,end]=clipRange();$('#timelineRange').textContent=`${time(start)} — ${time(end)}`;$('#speakerLanes').innerHTML=Object.keys(s.speakers).filter(k=>k!=='unassigned').map(key=>`<div class="speaker-lane" style="${speakerStyle(key)}" title="${escapeHTML(speakerName(key))}">${(s.speaker_turns||[]).filter(t=>t.speaker===key).map(t=>`<span class="speaker-interval" style="left:${Math.max(0,(t.start-start)/(end-start)*100)}%;width:${(t.end-t.start)/(end-start)*100}%"></span>`).join('')}</div>`).join('');}
async function importFile(file){
 if(!file||state.uploading)return;state.uploading=true;$('#importButton').disabled=true;$('#importButton').textContent='Importing recording…';
 try{const form=new FormData();form.append('file',file);const result=await api('/api/upload',{method:'POST',body:form});await refreshLibrary();await selectSession(result.id);toast('Recording imported. Choose an excerpt or the full recording.');}catch(e){toast(e.message,true);}finally{state.uploading=false;$('#importButton').disabled=false;$('#importButton').innerHTML=icon('plus')+' Import recording';$('#fileInput').value='';}
}
document.addEventListener('click',async event=>{
 const target=event.target.closest('button');if(!target)return;
 try{
  if(target.dataset.session)await selectSession(target.dataset.session);
  if(target.dataset.source){target.disabled=true;const result=await api('/api/import',{method:'POST',body:JSON.stringify({key:target.dataset.source})});await refreshLibrary();await selectSession(result.id);}
  if(target.dataset.word){const [id,index]=target.dataset.word.split(':');const t=state.session.segments.find(t=>t.id===id);if(t)playAt(t.words[Number(index)].start);}
  if(target.dataset.playTurn)playTurn(target.dataset.playTurn);
  if(target.dataset.seek)playAt(Number(target.dataset.seek));
  if(target.dataset.sample){const sample=sampleFor(target.dataset.sample);if(sample){await playAt(sample.start,sample.end);toast(`Listening to ${speakerName(target.dataset.sample)}. Enter a name when you recognise the voice.`);}}
  if(target.dataset.focusName){const input=Array.from(document.querySelectorAll('[data-speaker-name]')).find(e=>e.dataset.speakerName===target.dataset.focusName);input?.focus();input?.select();}
  if(target.dataset.filter){state.speakerFilter=target.dataset.filter;renderTranscript();$('#people').classList.remove('open');}
  if(target.dataset.edit){state.editing=state.editing===target.dataset.edit?null:target.dataset.edit;renderTranscript();$(`#edit-${state.editing}`)?.focus();}
  if(target.hasAttribute('data-cancel-edit')){state.editing=null;renderTranscript();}
  if(target.dataset.export){if(!state.session||state.session.status!=='ready'){toast('Finish transcription before exporting.',true);return;}window.location.href=`/api/sessions/${state.session.id}/export/${target.dataset.export}`;$('.export-menu').open=false;}
 }catch(e){toast(e.message,true);target.disabled=false;}
});
document.addEventListener('submit',async event=>{
 const form=event.target.closest('[data-edit-form]');if(!form)return;event.preventDefault();const values=new FormData(form);const button=form.querySelector('[type=submit]');button.disabled=true;
 try{state.session=await api(`/api/sessions/${state.session.id}/segments/${form.dataset.editForm}`,{method:'PATCH',body:JSON.stringify({text:values.get('text'),speaker:values.get('speaker'),reviewed:values.get('reviewed')==='on'})});state.editing=null;renderTranscript();renderSpeakers();toast('Correction saved on this Mac.');}catch(e){toast(e.message,true);button.disabled=false;}
});
document.addEventListener('focusout',event=>{if(event.target.matches('[data-speaker-name]'))renameSpeaker(event.target);});
document.addEventListener('keydown',event=>{
 if(event.target.matches('[data-speaker-name]')&&event.key==='Enter'){event.preventDefault();event.target.blur();return;}
 if((event.metaKey||event.ctrlKey)&&event.key.toLowerCase()==='k'){event.preventDefault();$('#searchInput').focus();return;}
 if(event.key==='Escape'){$('#library').classList.remove('open');$('#people').classList.remove('open');if(state.editing){state.editing=null;renderTranscript();}return;}
 if(event.target.closest('input,textarea,select,button,[contenteditable=true],summary,a'))return;
 if(event.code==='Space'){event.preventDefault();togglePlay();}
 if(event.key==='ArrowLeft'){event.preventDefault();state.endAt=null;audio.currentTime=Math.max(0,audio.currentTime-5);}
 if(event.key==='ArrowRight'){event.preventDefault();state.endAt=null;audio.currentTime=Math.min(audio.duration||Infinity,audio.currentTime+5);}
});
async function togglePlay(){if(!state.session)return;state.endAt=null;if(audio.paused){try{await audio.play();}catch{toast('Select a passage to start playback.',true);}}else audio.pause();}
$('#importButton').onclick=()=>$('#fileInput').click();$('#emptyImport').onclick=()=>$('#fileInput').click();$('#fileInput').onchange=e=>importFile(e.target.files[0]);
$('#libraryToggle').onclick=()=>$('#library').classList.toggle('open');$('#peopleToggle').onclick=()=>$('#people').classList.toggle('open');$('#peopleClose').onclick=()=>$('#people').classList.remove('open');
$('#allTab').onclick=()=>{state.reviewOnly=false;renderTranscript();};$('#reviewTab').onclick=()=>{state.reviewOnly=true;renderTranscript();};$('#searchInput').oninput=e=>{state.query=e.target.value;renderTranscript();};
$('#playButton').onclick=togglePlay;$('#backButton').onclick=()=>{state.endAt=null;audio.currentTime=Math.max(0,audio.currentTime-5);};$('#forwardButton').onclick=()=>{state.endAt=null;audio.currentTime=Math.min(audio.duration||Infinity,audio.currentTime+5);};
$('#speedSelect').onchange=e=>audio.playbackRate=Number(e.target.value);
$('#playerSeek').oninput=e=>{state.endAt=null;audio.currentTime=Number(e.target.value);updatePlayback();};$('#waveSeek').oninput=e=>{state.endAt=null;audio.currentTime=Number(e.target.value);updatePlayback();};
$('#volumeButton').onclick=()=>{audio.muted=!audio.muted;$('#volumeButton').innerHTML=icon(audio.muted?'muted':'volume');$('#volumeButton').setAttribute('aria-label',audio.muted?'Unmute audio':'Mute audio');};
audio.addEventListener('timeupdate',updatePlayback);audio.addEventListener('play',updatePlayback);audio.addEventListener('pause',updatePlayback);audio.addEventListener('ended',updatePlayback);audio.addEventListener('error',()=>toast('The audio could not be loaded. Check that its source file still exists.',true));window.addEventListener('resize',drawWaveform);
(async()=>{try{await refreshLibrary();const saved=localStorage.getItem('singlish-session');const first=state.library.find(s=>s.id===saved)||state.library.find(s=>s.status==='ready')||state.library[0];if(first)await selectSession(first.id);else{renderLibrary();$('.export-menu').hidden=true;$('#playButton').disabled=true;}}catch(e){toast(`Could not open your library: ${e.message}`,true);}})();
