import React, { useState, useEffect, useRef } from 'react';
import { Camera, AlertTriangle, MapPin, Users, Shield, Bell, Play, Pause, RotateCcw, Database, Loader, Lock, User, Eye, EyeOff, Activity, Target, LogOut } from 'lucide-react';
import './App.css';

const API_URL = 'http://localhost:5000';

export default function App() {
  const [auth, setAuth] = useState(false);
  const [user, setUser] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPwd, setShowPwd] = useState(false);
  const [loginErr, setLoginErr] = useState('');
  const [loginLoad, setLoginLoad] = useState(false);

  const [agents, setAgents] = useState([]);
  const [rangers, setRangers] = useState([]);
  const [poachers, setPoachers] = useState([]);
  const [cameras, setCameras] = useState([]);
  const [species, setSpecies] = useState(null);
  const [running, setRunning] = useState(false);
  const [loading, setLoading] = useState(false);
  const [alerts, setAlerts] = useState([]);
  const [speciesData, setSpeciesData] = useState({});
  const [stats, setStats] = useState({});
  const [connected, setConnected] = useState(false);
  const [step, setStep] = useState(0);
  const [villages, setVillages] = useState([]);
  const [forests, setForests] = useState([]);
  
  const canvas = useRef(null);
  const water = [{x:400,y:250,n:'River'},{x:150,y:400,n:'Pond'},{x:700,y:150,n:'Stream'}];

  useEffect(() => {
    if (localStorage.getItem('wl_auth') === 'true') {
      setAuth(true);
      setUser(localStorage.getItem('wl_user') || '');
    }
  }, []);

  const login = async (e) => {
    e.preventDefault();
    if (!username.trim() || !password.trim()) { setLoginErr('Enter credentials'); return; }
    setLoginLoad(true); setLoginErr('');
    try {
      const r = await fetch(`${API_URL}/api/login`, {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({username: username.trim(), password: password.trim()})
      });
      const d = await r.json();
      if (d.success) {
        setAuth(true); setUser(username);
        localStorage.setItem('wl_auth', 'true');
        localStorage.setItem('wl_user', username);
      } else setLoginErr(d.message || 'Failed');
    } catch { setLoginErr('Cannot connect to server'); }
    setLoginLoad(false);
  };

  const logout = () => {
    setAuth(false); setUser(''); setConnected(false); setRunning(false);
    localStorage.removeItem('wl_auth'); localStorage.removeItem('wl_user');
  };

  useEffect(() => { if (auth && !connected) initModel(); }, [auth]);

  const initModel = async () => {
    setLoading(true);
    try {
      const r = await fetch(`${API_URL}/api/init`);
      const d = await r.json();
      if (d.status === 'initialized') { setSpeciesData(d.species_data || {}); setConnected(true); await stepModel(); }
    } catch { setConnected(false); }
    setLoading(false);
  };

  const stepModel = async () => {
    try {
      const r = await fetch(`${API_URL}/api/step`, {method: 'POST', headers: {'Content-Type': 'application/json'}});
      const d = await r.json();
      setAgents(d.agents || []);
      setRangers(d.rangers || []);
      setPoachers(d.poachers || []);
      setCameras(d.cameras || []);
      setAlerts(d.alerts || []);
      setStats(d.stats || {});
      setStep(d.step || 0);
      setVillages(d.village_zones || []);
      setForests(d.forest_zones || []);
    } catch {}
  };

  useEffect(() => {
    if (!running || !connected) return;
    const i = setInterval(stepModel, 60);
    return () => clearInterval(i);
  }, [running, connected]);

  useEffect(() => {
    if (!canvas.current) return;
    const ctx = canvas.current.getContext('2d');
    const W = 1000, H = 650;

    ctx.fillStyle = '#1a472a'; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#0f3a20';
    for (let i = 0; i < 80; i++) { ctx.beginPath(); ctx.arc((i*137.5)%W, (i*217.3)%H, 25+(i%15), 0, Math.PI*2); ctx.fill(); }

    water.forEach(w => { ctx.fillStyle = '#4299E1'; ctx.beginPath(); ctx.arc(w.x, w.y, 30, 0, Math.PI*2); ctx.fill(); ctx.font = '20px Arial'; ctx.fillText('💧', w.x-10, w.y+7); });

    ctx.setLineDash([8, 4]);
    villages.forEach(z => {
      ctx.strokeStyle = '#FFD700'; ctx.lineWidth = 3; ctx.strokeRect(z.x, z.y, z.width, z.height);
      ctx.fillStyle = 'rgba(255,215,0,0.15)'; ctx.fillRect(z.x, z.y, z.width, z.height);
      ctx.fillStyle = '#FFD700'; ctx.font = 'bold 11px Arial'; ctx.fillText('📹 '+z.name, z.x+5, z.y-8);
    });
    forests.forEach(z => {
      ctx.strokeStyle = '#10B981'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(z.x, z.y, z.radius, 0, Math.PI*2); ctx.stroke();
      ctx.fillStyle = 'rgba(16,185,129,0.1)'; ctx.fill();
      ctx.fillStyle = '#10B981'; ctx.font = 'bold 10px Arial'; ctx.fillText('📹 '+z.name, z.x-50, z.y-z.radius-8);
    });
    ctx.setLineDash([]);

    cameras.forEach(c => { ctx.strokeStyle = c.type==='village' ? 'rgba(255,215,0,0.25)' : 'rgba(16,185,129,0.25)'; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(c.x, c.y, c.radius, 0, Math.PI*2); ctx.stroke(); });

    agents.forEach(a => {
      const col = speciesData[a.scientificName]?.color || '#666';
      if (species === a.scientificName) { ctx.strokeStyle = '#FFD700'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(a.x, a.y, 14, 0, Math.PI*2); ctx.stroke(); }
      if (a.state === 'fleeing') { ctx.strokeStyle = '#FF0000'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(a.x, a.y, 16, 0, Math.PI*2); ctx.stroke(); }
      ctx.fillStyle = col; ctx.beginPath(); ctx.arc(a.x, a.y, 7, 0, Math.PI*2); ctx.fill();
      ctx.font = '14px Arial'; ctx.fillText(speciesData[a.scientificName]?.emoji || '🐾', a.x-7, a.y-9);
    });

    rangers.forEach(r => {
      if (r.path?.length) { ctx.strokeStyle = '#3B82F6'; ctx.lineWidth = 2; ctx.setLineDash([5,5]); ctx.beginPath(); ctx.moveTo(r.x, r.y); r.path.forEach(p => ctx.lineTo(p[0], p[1])); ctx.stroke(); ctx.setLineDash([]); }
      ctx.fillStyle = r.state==='responding' ? '#EF4444' : '#3B82F6'; ctx.beginPath(); ctx.arc(r.x, r.y, 12, 0, Math.PI*2); ctx.fill();
      ctx.font = '16px Arial'; ctx.fillText('👮', r.x-8, r.y-12);
      if (r.state==='responding') { ctx.strokeStyle = '#EF4444'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(r.x, r.y, 18, 0, Math.PI*2); ctx.stroke(); }
    });

    poachers.forEach(p => {
      if (p.captured) { ctx.fillStyle = '#6B7280'; ctx.beginPath(); ctx.arc(p.x, p.y, 10, 0, Math.PI*2); ctx.fill(); ctx.font = '14px Arial'; ctx.fillText('❌', p.x-7, p.y-10); }
      else { ctx.strokeStyle = '#DC2626'; ctx.lineWidth = 2; ctx.setLineDash([4,4]); ctx.beginPath(); ctx.arc(p.x, p.y, 14, 0, Math.PI*2); ctx.stroke(); ctx.setLineDash([]);
        ctx.fillStyle = '#DC2626'; ctx.beginPath(); ctx.arc(p.x, p.y, 9, 0, Math.PI*2); ctx.fill(); ctx.font = '16px Arial'; ctx.fillText('🎯', p.x-8, p.y-10); }
    });
  }, [agents, rangers, poachers, cameras, species, speciesData, villages, forests]);

  if (!auth) return (
    <div className="login-container">
      <div className="login-card">
        <div className="login-header"><Shield className="login-icon" /><h1>Wildlife Conservation</h1><p>AI-Powered Forest Monitoring</p></div>
        <form onSubmit={login} className="login-form">
          <div className="input-group"><User className="input-icon" /><input type="text" placeholder="Username" value={username} onChange={e => setUsername(e.target.value)} /></div>
          <div className="input-group"><Lock className="input-icon" /><input type={showPwd ? 'text' : 'password'} placeholder="Password" value={password} onChange={e => setPassword(e.target.value)} />
            <button type="button" className="password-toggle" onClick={() => setShowPwd(!showPwd)}>{showPwd ? <EyeOff size={20}/> : <Eye size={20}/>}</button></div>
          {loginErr && <div className="login-error"><AlertTriangle size={16}/><span>{loginErr}</span></div>}
          <button type="submit" className="login-button" disabled={loginLoad}>{loginLoad ? <><Loader className="spinning" size={20}/> Connecting...</> : <><Shield size={20}/> Login</>}</button>
        </form>
        <div className="login-info"><p>✨ Enter ANY username/password</p><p style={{fontSize:'12px',color:'#999',marginTop:'10px'}}>Backend: <code>python mesa_backend.py</code></p></div>
      </div>
    </div>
  );

  if (loading) return (
    <div className="loading-container"><div className="loading-card"><Loader className="loading-spinner"/><h2 className="loading-title">Initializing AI System</h2><p className="loading-text">Loading Mesa agents...</p></div></div>
  );

  if (!connected) return (
    <div className="error-container"><div className="error-card"><AlertTriangle className="error-icon"/><h2 className="error-title">Connection Failed</h2><p className="error-text">Run: <code>python mesa_backend.py</code></p>
      <button onClick={initModel} className="btn-retry">Retry</button><button onClick={logout} className="btn-retry" style={{marginTop:'10px',background:'#666'}}>Back</button></div></div>
  );

  return (
    <div className="wildlife-container">
      <div className="main-content">
        <div className="header-card">
          <div className="header-content">
            <div className="header-title-section">
              <h1><Shield size={32}/> AI Wildlife Conservation System</h1>
              <div className="header-stats">
                <span><User size={14}/> {user}</span>
                <span><Database size={14}/> GBIF</span>
                <span><Activity size={14}/> {agents.length} Animals</span>
                <span><Camera size={14}/> {cameras.length} Cameras</span>
                <span><Target size={14}/> {rangers.length} Rangers</span>
                <span style={{color:'#DC2626'}}><AlertTriangle size={14}/> {poachers.filter(p=>!p.captured).length} Threats</span>
              </div>
            </div>
            <div className="button-group">
              <button onClick={() => setRunning(!running)} className={running ? 'btn btn-pause' : 'btn btn-start'}>{running ? <Pause size={20}/> : <Play size={20}/>}{running ? 'Pause' : 'Start'}</button>
              <button onClick={initModel} className="btn btn-reload"><RotateCcw size={20}/> Reload</button>
              <button onClick={logout} className="btn btn-logout"><LogOut size={20}/> Logout</button>
            </div>
          </div>
        </div>

        <div className="main-grid">
          <div>
            <div className="card">
              <h2 className="card-header"><Users size={24}/> Species ({Object.keys(speciesData).length})</h2>
              <div className="species-list">
                {Object.entries(speciesData).map(([k, s]) => (
                  <div key={k} onClick={() => setSpecies(species===k ? null : k)} className={`species-item ${species===k ? 'selected' : ''}`}>
                    <div className="species-header"><span className="species-emoji">{s.emoji}</span><span className="species-count">{stats[k]||0}</span></div>
                    <div className="species-name">{s.commonName}</div>
                    <div className="species-scientific">{s.scientificName}</div>
                    <div className="species-gbif"><MapPin size={12}/> {(s.occurrences||0).toLocaleString()} GBIF records</div>
                  </div>
                ))}
              </div>
            </div>
            <div className="status-card">
              <h3 className="card-header" style={{fontSize:'16px'}}>System Status</h3>
              <div className="status-item"><Camera size={16}/><span>Cameras:</span><strong>{cameras.length}</strong></div>
              <div className="status-item"><Target size={16}/><span>Rangers:</span><strong>{rangers.length}</strong></div>
              <div className="status-item"><Activity size={16}/><span>Responding:</span><strong>{rangers.filter(r=>r.state==='responding').length}</strong></div>
              <div className="status-item status-danger"><AlertTriangle size={16}/><span>Threats:</span><strong>{poachers.filter(p=>!p.captured).length}</strong></div>
              <div className="status-item status-success"><Shield size={16}/><span>Captured:</span><strong>{poachers.filter(p=>p.captured).length}</strong></div>
            </div>
          </div>

          <div className="map-container">
            <div className="map-header"><h2 className="card-header"><MapPin size={24}/> Live AI Monitoring</h2>
              <div className="map-legend"><span>💧Water</span><span>📹Cameras</span><span>👮Rangers</span><span style={{color:'#DC2626'}}>🎯Poachers</span></div>
            </div>
            <canvas ref={canvas} width={1000} height={650} className="ecosystem-canvas"/>
            <div className="map-info"><span>Step: {step}</span><span>Yellow=Villages | Green=Forest</span></div>
          </div>

          <div className="card">
            <div className="alerts-header"><h2 className="alerts-title"><Bell size={24}/> Alerts</h2><div className="alerts-badge">{alerts.length}</div></div>
            <div className="alerts-container">
              {alerts.length === 0 ? <div className="empty-state"><Camera className="empty-icon"/><p className="empty-text">No threats detected</p></div> :
                alerts.slice().reverse().map(a => (
                  <div key={a.id} className={`alert-item alert-${a.severity}`}>
                    <div className="alert-content"><span className="alert-emoji">{a.emoji}</span>
                      <div className="alert-details"><div className="alert-species">{a.species}</div><div className="alert-location">📍 {a.location}</div><div className="alert-time">{a.time}</div></div>
                    </div>
                    <div className="alert-action">{a.type==='poacher' ? '👮 Rangers dispatched (A*)' : a.type==='capture' ? '✅ Neutralized' : '🚨 Village notified'}</div>
                  </div>
                ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}