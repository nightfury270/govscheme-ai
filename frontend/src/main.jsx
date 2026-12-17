import React,{useEffect,useMemo,useState} from 'react';
import{createRoot}from'react-dom/client';
import{Search,LayoutDashboard,Compass,Bookmark,ShieldCheck,Menu,ArrowUpRight,ArrowRight,SlidersHorizontal,MapPin,Building2,GraduationCap,HeartPulse,Tractor,BriefcaseBusiness,Home,Users,CheckCircle2,Clock3,ExternalLink,LogIn,UserPlus,LogOut,Plus,Database,RefreshCw,Info,ChevronRight,Sparkles,Moon,Sun}from'lucide-react';
import'./style.css';

const API=import.meta.env.VITE_API_URL||'http://localhost:8000';

const categories=[
['All schemes',''],
['Agriculture','Agriculture'],
['Education','Education'],
['Health','Health'],
['Housing','Housing'],
['Business','Business & Entrepreneurship'],
['Livelihood','Livelihood'],
['Skills & Employment','Skills & Employment'],
['Banking','Banking & Financial Services'],
['Women & Child','Women & Child']
];

const iconFor=c=>c==='Agriculture'?Tractor:c==='Education'?GraduationCap:c==='Health'?HeartPulse:c==='Housing'?Home:c.includes('Business')?BriefcaseBusiness:Users;

function App(){
const[page,setPage]=useState('Overview'),
[schemes,setSchemes]=useState([]),
[meta,setMeta]=useState({categories:[],count:0}),
[totalCount,setTotalCount]=useState(0),
[pageOffset,setPageOffset]=useState(0),
[query,setQuery]=useState(''),
[category,setCategory]=useState(''),
[state,setState]=useState(''),
[loading,setLoading]=useState(true),
[token,setToken]=useState(localStorage.token||''),
[user,setUser]=useState(null),
[saved,setSaved]=useState([]),
[selected,setSelected]=useState(null),
[profile,setProfile]=useState({age:'',state:'Tamil Nadu',annual_income:'',gender:'',occupation:'',category:'',rural_urban:'',disability:false}),
[matches,setMatches]=useState([]),
[auth,setAuth]=useState(false),
[authMode,setAuthMode]=useState('login'),
[notice,setNotice]=useState(''),
[mobile,setMobile]=useState(false),
[theme,setTheme]=useState(()=>localStorage.getItem('govscheme-theme')||'light');

const headers=token?{Authorization:`Bearer ${token}`,'Content-Type':'application/json'}:{'Content-Type':'application/json'};

// Apply and remember selected theme
useEffect(()=>{
document.documentElement.setAttribute('data-theme',theme);
localStorage.setItem('govscheme-theme',theme);
},[theme]);

async function load(offset=0){
setLoading(true);
try{
let p=new URLSearchParams({limit:'24',offset:String(offset)});
if(query)p.set('q',query);
if(category)p.set('category',category);
if(state)p.set('state',state);
let r=await fetch(`${API}/api/schemes?${p}`);
let d=await r.json();
setSchemes(d.items||[]);
setTotalCount(d.total||0);
setPageOffset(d.offset||0);
let m=await fetch(`${API}/api/meta`).then(x=>x.json());
setMeta(m);
}catch(e){
setNotice('Cannot reach API. Start the backend using the instructions in README.');
}finally{
setLoading(false);
}
}

useEffect(()=>{load(0)},[query,category,state]);

useEffect(()=>{
if(token)fetch(`${API}/api/auth/me`,{headers})
.then(r=>r.ok?r.json():null)
.then(setUser).catch(()=>{});
},[token]);

useEffect(()=>{
if(token)fetch(`${API}/api/saved`,{headers})
.then(r=>r.json())
.then(d=>setSaved(d.items||[])).catch(()=>{});
},[token]);

async function doAuth(e){
e.preventDefault();
let f=new FormData(e.currentTarget);
let body=Object.fromEntries(f.entries());
try{
let r=await fetch(`${API}/api/auth/${authMode==='login'?'login':'register'}`,{
method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify(body)
});
let d=await r.json();
if(!r.ok)throw Error(d.detail||'Authentication failed');
localStorage.token=d.access_token;
setToken(d.access_token);
setUser(d.user);
setAuth(false);
setNotice('Welcome to GovScheme AI.');
}catch(err){
setNotice(err.message);
}
}

async function save(s){
if(!token){
setAuth(true);
return;
}
let exists=saved.some(x=>x.id===s.id);
await fetch(`${API}/api/saved/${s.id}`,{
method:exists?'DELETE':'POST',
headers
});
setSaved(exists?saved.filter(x=>x.id!==s.id):[...saved,s]);
}

async function check(){
let body={
query:query||'Find schemes relevant to my profile',
profile:Object.fromEntries(Object.entries(profile).map(([k,v])=>[k,v===''?null:v])),
state:profile.state||null,
limit:30
};
let r=await fetch(`${API}/api/eligibility/check`,{
method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify(body)
});
let d=await r.json();
setMatches(d.results||[]);
setPage('Eligibility check');
}

const count=totalCount;
const filteredSaved=page==='Saved schemes';
const shown=filteredSaved?saved:schemes;

function nav(p){
setPage(p);
setSelected(null);
setMobile(false);
}

return <div className="app">

<aside className={`sidebar ${mobile?'open':''}`}>

<div className="brand">
<div className="brandmark">G<span>✳</span></div>
<div>
<b>govscheme<span>.ai</span></b>
<small>PUBLIC BENEFIT DISCOVERY</small>
</div>
</div>

<div className="workspace">
<span className="workspace-dot"/> CITIZEN WORKSPACE
</div>

<div className="navlabel">WORKSPACE</div>

<nav>
{[['Overview',LayoutDashboard],['Find schemes',Compass],['Eligibility check',ShieldCheck],['Saved schemes',Bookmark]].map(([n,I])=>
<button className={page===n?'active':''} onClick={()=>nav(n)}>
<I size={18}/>
{n}
{n==='Saved schemes'&&saved.length>0&&<em>{saved.length}</em>}
</button>)}
</nav>

<div className="side-bottom">

<div className="trust-card">
<div className="trust-icon"><ShieldCheck size={18}/></div>
<b>Guidance you can verify</b>
<p>Every scheme links back to its official source. Final decisions remain with the government authority.</p>
</div>

<div className="profile-row">
<div className="avatar">{user?.name?.[0]||'G'}</div>
<div className="profile-text">
<b>{user?.name||'Guest citizen'}</b>
<small>{user?.email||'Explore without signing in'}</small>
</div>

{user?
<button className="iconbtn" onClick={()=>{
localStorage.removeItem('token');
setToken('');
setUser(null);
}}>
<LogOut size={16}/>
</button>
:
<button className="iconbtn" onClick={()=>setAuth(true)}>
<LogIn size={16}/>
</button>}
</div>
</div>
</aside>

<main className="main">

<header className="topbar">

<button className="mobilemenu" onClick={()=>setMobile(!mobile)}>
<Menu/>
</button>

<div className="crumb">
Workspace <ChevronRight size={14}/>
<b>{selected?'Scheme details':page}</b>
</div>

<div className="top-actions">

{/* DARK MODE TOGGLE */}
<button
className="theme-toggle"
type="button"
onClick={()=>setTheme(current=>current==='light'?'dark':'light')}
title={theme==='light'?'Switch to dark mode':'Switch to light mode'}
aria-label={theme==='light'?'Switch to dark mode':'Switch to light mode'}
>
{theme==='light'?<Moon size={18}/>:<Sun size={18}/>}
</button>

<span className="live"><i/> API CONNECTED</span>

{user?
<span className="topuser">{user.name}</span>
:
<button className="signin" onClick={()=>setAuth(true)}>
Sign in <ArrowUpRight size={14}/>
</button>}

</div>
</header>

{notice&&
<div className="notice">
<Info size={16}/>
{notice}
<button onClick={()=>setNotice('')}>×</button>
</div>}

{selected?

<section className="content">

<button className="back" onClick={()=>setSelected(null)}>
← Back to schemes
</button>

<div className="detail-hero">
<span className="eyebrow">OFFICIAL SCHEME INFORMATION</span>
<h1>{selected.name}</h1>
<p>{selected.summary}</p>

<div className="detail-meta">
<span><Building2 size={15}/>{selected.ministry}</span>
<span><MapPin size={15}/>{selected.jurisdiction}</span>
<span>{selected.category}</span>
</div>

<div className="detail-actions">
<button className="primary" onClick={()=>window.open(selected.official_url,'_blank')}>
Visit official scheme <ExternalLink size={16}/>
</button>
<button className="secondary" onClick={()=>save(selected)}>
<Bookmark size={16}/>
{saved.some(x=>x.id===selected.id)?'Saved':'Save scheme'}
</button>
</div>
</div>

<div className="detail-grid">

<div className="panel">
<h3>Benefits</h3>
<p>{selected.benefits}</p>

<h3>Eligibility conditions</h3>
<ul>{(selected.eligibility||[]).map(x=><li>{x}</li>)}</ul>

<div className="caution">
<Info size={17}/>
<span>Eligibility is not automatically certified by GovScheme AI. Review the current official guidelines before applying.</span>
</div>
</div>

<div className="panel">
<h3>Documents to prepare</h3>
<ul>{(selected.documents||[]).map(x=><li>{x}</li>)}</ul>

<h3>How to proceed</h3>
<ol>{(selected.application_steps||[]).map(x=><li>{x}</li>)}</ol>

<div className="sourcebox">
<span>SOURCE OF RECORD</span>
<b>{selected.source_name}</b>
<small>Reference checked: {selected.source_checked}</small>
<a href={selected.official_url} target="_blank">
Open official source <ExternalLink size={13}/>
</a>
</div>
</div>
</div>
</section>

:page==='Eligibility check'?

<section className="content">

<div className="pagehead">
<span className="eyebrow">PERSONALISED DISCOVERY</span>
<h1>Check what may fit you.</h1>
<p>Share only the details you are comfortable providing. Missing information stays unknown.</p>
</div>

<div className="panel formpanel">

<div className="formtitle">
<div>
<h2>Your profile</h2>
<p>Used for discovery and a transparent checklist, not an official decision.</p>
</div>
<span className="optional">OPTIONAL FIELDS</span>
</div>

<div className="formgrid">
{[['age','Age','number'],['state','State / UT','text'],['annual_income','Annual household income (₹)','number'],['gender','Gender','text'],['occupation','Occupation','text'],['category','Social category (if relevant)','text'],['rural_urban','Residence (rural / urban)','text']].map(([k,l,t])=>
<label>
{l}
<input
type={t}
value={profile[k]}
placeholder={k==='state'?'e.g. Tamil Nadu':'Enter '+l.toLowerCase()}
onChange={e=>setProfile({...profile,[k]:e.target.value})}
/>
</label>)}
</div>

<button className="primary" onClick={check}>
Find relevant schemes <ArrowRight size={16}/>
</button>
</div>

{matches.length>0&&<>
<div className="sectiontitle">
<h2>Potential matches</h2>
<span>{matches.length} results</span>
</div>

<div className="schemegrid">
{matches.map(m=>
<SchemeCard
s={m.scheme}
score={m.relevance_score}
onOpen={setSelected}
onSave={save}
saved={saved.some(x=>x.id===m.scheme.id)}
/>)}
</div>
</>}
</section>

:

<section className="content">

{page==='Overview'?

<>

<div className="hero">

<div className="hero-copy">
<span className="eyebrow light">INDIA'S PUBLIC BENEFIT DISCOVERY DESK</span>

<h1>Find the support<br/>you <i>deserve.</i></h1>

<p>One place to discover government schemes, understand their conditions and take the next step with confidence.</p>

<button className="hero-cta" onClick={()=>nav('Find schemes')}>
Explore schemes <ArrowRight size={17}/>
</button>

<div className="hero-proof">
<span><CheckCircle2 size={14}/> Official-source references</span>
<span><ShieldCheck size={14}/> Privacy-conscious</span>
</div>
</div>

<div className="hero-art">
<div className="orbit orbit1"/>
<div className="orbit orbit2"/>

<div className="art-card">
<div className="art-top">
<span>SCHEME MATCH</span>
<span className="matchpill">DISCOVER</span>
</div>

<div className="art-symbol">✳</div>
<h3>Opportunity<br/>starts with access.</h3>

<div className="art-lines">
<i/><i/><i/>
</div>

<div className="art-bottom">
<span>PUBLIC BENEFITS</span>
<ArrowUpRight size={18}/>
</div>
</div>

<div className="float-tag tag-one">
<CheckCircle2 size={15}/> Source linked
</div>

<div className="float-tag tag-two">
<Sparkles size={15}/> Smarter discovery
</div>
</div>
</div>

<div className="statrow">
<div><b>{meta.count||count}</b><span>ACTIVE SCHEMES IN DATABASE</span></div>
<div><b>14</b><span>DISCOVERY CATEGORIES</span></div>
<div><b>01</b><span>OFFICIAL SOURCE FIRST</span></div>
<div className="statnote">
<Info size={15}/> Catalogue coverage depends on the records imported and their source verification.
</div>
</div>

<div className="sectiontitle">
<div>
<span className="eyebrow">START WITH A NEED</span>
<h2>What are you looking for?</h2>
</div>
<button className="textlink" onClick={()=>nav('Find schemes')}>
Browse all schemes <ArrowRight size={15}/>
</button>
</div>

<div className="categorygrid">
{[['Agriculture',Tractor,'Farmer support & crop protection'],['Education',GraduationCap,'Scholarships & learning'],['Health',HeartPulse,'Healthcare access'],['Housing',Home,'Housing assistance'],['Business',BriefcaseBusiness,'Enterprise & credit'],['Livelihood',Users,'Rural livelihoods']].map(([n,I,d])=>
<button className="category" onClick={()=>{
setCategory(n==='Business'?'Business & Entrepreneurship':n);
nav('Find schemes');
}}>
<div className="cat-icon"><I size={21}/></div>
<b>{n}</b>
<small>{d}</small>
<ArrowUpRight className="cat-arrow" size={16}/>
</button>)}
</div>

<div className="sectiontitle">
<div>
<span className="eyebrow">FEATURED IN THE CATALOGUE</span>
<h2>Explore popular schemes</h2>
</div>
<button className="textlink" onClick={()=>nav('Find schemes')}>
View all <ArrowRight size={15}/>
</button>
</div>

<div className="schemegrid">
{schemes.slice(0,3).map(s=>
<SchemeCard
s={s}
onOpen={setSelected}
onSave={save}
saved={saved.some(x=>x.id===s.id)}
/>)}
</div>

</>

:

<>

<div className="pagehead">
<span className="eyebrow">SCHEME DIRECTORY</span>
<h1>{filteredSaved?'Your saved schemes':'Find the right scheme.'}</h1>
<p>Search by everyday needs, scheme names or government departments.</p>
</div>

<div className="searchbar">
<Search size={19}/>
<input
value={query}
onChange={e=>setQuery(e.target.value)}
placeholder="Try ‘help with farming’, ‘scholarship’ or ‘housing’..."
/>
<button>
<SlidersHorizontal size={17}/> Filters
</button>
</div>

<div className="filterrow">

<div className="chips">
{categories.map(([n,v])=>
<button
className={category===v?'selected':''}
onClick={()=>setCategory(v)}
>
{n}
</button>)}
</div>

<select value={state} onChange={e=>setState(e.target.value)}>
<option value="">All states / UTs</option>
{meta.states?.map(s=><option>{s}</option>)}
</select>

</div>

<div className="resultshead">
<b>{filteredSaved?shown.length:count} schemes</b>
<span>Showing {filteredSaved?shown.length:Math.min(pageOffset+schemes.length,totalCount)} of {totalCount} · Database-backed results</span>
</div>

{loading?
<div className="loading">Loading scheme records…</div>
:
shown.length?
<div className="schemegrid">
{shown.map(s=>
<SchemeCard
s={s}
onOpen={setSelected}
onSave={save}
saved={saved.some(x=>x.id===s.id)}
/>)}
</div>
:
<div className="empty">
<Database size={30}/>
<h3>No schemes found</h3>
<p>Try another keyword or category.</p>
</div>}

{!filteredSaved&&
<div className="pagination">
<button disabled={pageOffset===0||loading} onClick={()=>load(Math.max(0,pageOffset-24))}>
← Previous
</button>
<span>Page {Math.floor(pageOffset/24)+1} of {Math.max(1,Math.ceil(totalCount/24))}</span>
<button disabled={pageOffset+schemes.length>=totalCount||loading} onClick={()=>load(pageOffset+24)}>
Next →
</button>
</div>}

<div className="catalog-note">
<Info size={17}/>
<div>
<b>About this catalogue</b>
<p>Records are imported from a published MyScheme-derived extract. This is not a live official government feed; verify scheme details and eligibility with the linked authority.</p>
<a href="https://search.myscheme.gov.in/" target="_blank">
Browse the official myScheme catalogue <ExternalLink size={13}/>
</a>
</div>
</div>

</>}
</section>}

<footer>
<div className="footerbrand">govscheme<span>.ai</span></div>
<span>Built for transparent discovery. Not an official government portal.</span>
<span>© 2026 GovScheme AI</span>
</footer>

</main>

{auth&&
<div className="modalback" onClick={()=>setAuth(false)}>
<form className="authmodal" onSubmit={doAuth} onClick={e=>e.stopPropagation()}>

<button type="button" className="modalclose" onClick={()=>setAuth(false)}>×</button>

<div className="brandmark">G<span>✳</span></div>
<span className="eyebrow">YOUR CITIZEN WORKSPACE</span>

<h2>{authMode==='login'?'Welcome back':'Create your account'}</h2>
<p>Save schemes and keep your discovery journey together.</p>

{authMode==='register'&&
<label>
Full name
<input name="name" required placeholder="Your name"/>
</label>}

<label>
Email address
<input name="email" type="email" required placeholder="you@example.com"/>
</label>

<label>
Password
<input name="password" type="password" required minLength="8" placeholder="At least 8 characters"/>
</label>

<button className="primary full">
{authMode==='login'?'Sign in':'Create account'} <ArrowRight size={16}/>
</button>

<button type="button" className="switchauth" onClick={()=>setAuthMode(authMode==='login'?'register':'login')}>
{authMode==='login'?"New here? Create an account":"Already registered? Sign in"}
</button>

</form>
</div>}

</div>
}

function SchemeCard({s,onOpen,onSave,saved,score}){
let I=iconFor(s.category);

return <article className="schemecard">

<div className="cardtop">
<div className="schemeicon"><I size={20}/></div>
<button className={`savebtn ${saved?'is-saved':''}`} onClick={()=>onSave(s)} title="Save scheme">
<Bookmark size={17}/>
</button>
</div>

<div className="tagrow">
<span>{s.category}</span>
<span>{s.jurisdiction}</span>
</div>

<h3>{s.name}</h3>
<p>{s.summary}</p>

<div className="cardministry">
<Building2 size={14}/>{s.ministry}
</div>

{score!==undefined&&
<div className="scoreline">
<span>Search relevance</span>
<b>{score>0?'Relevant text found':'Related category'}</b>
</div>}

<div className="cardfoot">
<button onClick={()=>onOpen(s)}>
View scheme details <ArrowRight size={15}/>
</button>
<a href={s.official_url} target="_blank" title="Official source">
<ExternalLink size={15}/>
</a>
</div>

</article>
}

createRoot(document.getElementById('root')).render(<App/>);