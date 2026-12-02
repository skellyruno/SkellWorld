-- Run ONLY in an isolated disposable REAPER process. Generated config supplies exact FX name and paths.
-- ReaScript state/project smoke test, not live audio, editor stress or physical device verification.
local cfg = assert(dofile(os.getenv('SKELL_REAPER_QA_CONFIG') or error('QA config missing')))
local function log(s)
  local f=assert(io.open(cfg.report,'a')); f:write(s,'\n'); f:close()
end
local function require_ok(ok, why) if not ok then error(why) end end
local function run()
  log('REAPER_VERSION '..reaper.GetAppVersion())
  require_ok(reaper.CountTracks(0)==0, 'Refusing nonempty project')
  -- Require a unique exact enumerated FX name. No fuzzy matches or substitutes.
  local hits={}
  local i=0
  while true do
    local ok,name,ident=reaper.EnumInstalledFX(i)
    if not ok then break end
    if name==cfg.fx_name then hits[#hits+1]={name=name,ident=ident} end
    i=i+1
  end
  require_ok(#hits==1, 'Expected one exact installed FX; inspect isolated scan')
  log('DISCOVERED '..hits[1].name..' | '..hits[1].ident)
  reaper.InsertTrackAtIndex(0,false)
  local track=reaper.GetTrack(0,0)
  local fx=reaper.TrackFX_AddByName(track,hits[1].name,false,-1)
  require_ok(fx>=0,'FX insertion failed')
  local ok,ident=reaper.TrackFX_GetNamedConfigParm(track,fx,'fx_ident')
  require_ok(ok and ident==hits[1].ident,'FX identity differs from selected class')
  local n=reaper.TrackFX_GetNumParams(track,fx)
  require_ok(n>0,'No parameters exposed')
  require_ok(cfg.param_index>=0 and cfg.param_index<n,'Parameter index out of range')
  local _,name=reaper.TrackFX_GetParamName(track,fx,cfg.param_index,'')
  require_ok(name==cfg.param_name,'Parameter identity mismatch')
  local initial=reaper.TrackFX_GetParamNormalized(track,fx,cfg.param_index)
  local target=initial>.5 and .25 or .75
  require_ok(reaper.TrackFX_SetParamNormalized(track,fx,cfg.param_index,target),'Parameter set failed')
  local before=reaper.TrackFX_GetParamNormalized(track,fx,cfg.param_index)
  require_ok(math.abs(before-target)<.005,'Parameter readback mismatch')
  local got,chunk=reaper.GetTrackStateChunk(track,'',false)
  require_ok(got and #chunk>0,'Track state save failed')
  reaper.InsertTrackAtIndex(1,false)
  local fresh=reaper.GetTrack(0,1)
  require_ok(reaper.SetTrackStateChunk(fresh,chunk,false),'Fresh track restore failed')
  require_ok(reaper.TrackFX_GetCount(fresh)==1,'Restored FX count mismatch')
  local valid,restored_ident=reaper.TrackFX_GetNamedConfigParm(fresh,0,'fx_ident')
  require_ok(valid and restored_ident==ident,'Restored FX identity mismatch')
  local after=reaper.TrackFX_GetParamNormalized(fresh,0,cfg.param_index)
  require_ok(math.abs(before-after)<.005,'Parameter recall mismatch')
  reaper.Main_SaveProjectEx(0,cfg.project,0)
  local p=io.open(cfg.project,'rb'); require_ok(p~=nil,'Project file missing'); p:close()
  log(string.format('PASS host=REAPER parameters=%d state_bytes=%d recall_error=%.9g',n,#chunk,math.abs(before-after)))
end
local ok,err=xpcall(run,debug.traceback)
if not ok then log('FAIL '..tostring(err)) end
-- This is a disposable new instance. Do not suppress evaluation/license prompts.
reaper.Main_OnCommand(40004,0) -- quit; parent enforces timeout on any unexpected dialog
