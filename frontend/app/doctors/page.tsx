"use client";
import Sidebar,{Header,useGuard} from "../components/Sidebar";
import {api,fileUrl} from "../lib/api";
import {useEffect,useState} from "react";
const WA=()=><svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm5.2 14.2c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.4-.7-2.9-1.2-4.7-4.1-4.9-4.3-.1-.2-1.1-1.5-1.1-2.9s.7-2 1-2.3c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .6l-.4.6-.4.5c-.1.1-.3.3-.1.6.2.3.8 1.4 1.8 2.2 1.2 1.1 2.3 1.5 2.6 1.6.3.1.5.1.7-.1l1-1.2c.2-.3.4-.2.7-.1l2.1 1c.3.2.5.3.6.4 0 .1 0 .7-.2 1.2Z"/></svg>;
const PH=()=><svg viewBox="0 0 24 24" width="17" height="17" fill="currentColor" aria-hidden="true"><path d="M6.6 10.8c1.4 2.8 3.8 5.1 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1C10.6 21 3 13.4 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.2.2 2.4.6 3.6.1.3 0 .7-.2 1l-2.3 2.2Z"/></svg>;
export default function Doctors(){ useGuard();
 const [q,setQ]=useState(""); const [specialty,setSpecialty]=useState(""); const [city,setCity]=useState(""); const [years,setYears]=useState(0); const [language,setLanguage]=useState(""); const [sort,setSort]=useState("");
 const [showForm,setShowForm]=useState(false); const [profile,setProfile]=useState<any>(null); const [submitted,setSubmitted]=useState(false);
 const [doctors,setDoctors]=useState<any[]>([]); const [pending,setPending]=useState<any[]|null>(null); const [error,setError]=useState(""); const [busy,setBusy]=useState(false);
 const load=()=>{api("/doctors").then(d=>setDoctors(d.doctors)).catch(e=>setError(e.message));};
 useEffect(()=>{load();api("/auth/me").then(me=>{if(me.roles.includes("admin"))api("/admin/doctors/pending").then(d=>setPending(d.doctors));}).catch(()=>undefined);},[]);
 const review=async(id:string,action:string)=>{try{await api(`/admin/doctors/${id}/${action}`,{method:"POST"});setPending(p=>(p||[]).filter(x=>x.id!==id));load();}catch(e:any){setError(e.message);}};
 async function submit(e:React.FormEvent<HTMLFormElement>){e.preventDefault();const f=new FormData(e.currentTarget);const photo=f.get("photo") as File|null;f.delete("photo");setBusy(true);setError("");
  try{const {experience_years,...rest}=Object.fromEntries(f) as Record<string,string>;
   const d=await api("/doctors/submit",{method:"POST",body:{...rest,experience_years:Number(experience_years||0)}});
   if(photo?.size){const p=new FormData();p.append("file",photo);await api(`/doctors/${d.id}/photo`,{method:"POST",form:p}).catch(x=>setError(`Your profile was sent, but the photo was not: ${x.message}`));}
   setSubmitted(true);}catch(x:any){setError(x.message);}
  setBusy(false);}
 const options=(get:(d:any)=>string)=>[...new Set(doctors.flatMap(d=>get(d).split(",").map(x=>x.trim())).filter(Boolean))].sort();
 const fits=(d:any)=>[d.full_name,d.specialty,d.clinic].join(" ").toLowerCase().includes(q.trim().toLowerCase())&&(!specialty||d.specialty===specialty)&&(!city||[d.city,d.country].includes(city))&&d.experience_years>=years&&(!language||d.languages.toLowerCase().includes(language.toLowerCase()));
 const match=doctors.find(d=>d.featured&&fits(d)); const joined=doctors.filter(d=>!d.featured&&fits(d)).sort((a,b)=>sort==="years"?b.experience_years-a.experience_years:sort==="name"?a.full_name.localeCompare(b.full_name):0);
 return <main className="auth-shell">
  <Header/>
  <div className="dash-body">
   <Sidebar current="Doctors"/>
   <section className="chat-main">
    <div className="doctors-hero"><img className="doctors-hero-bg" src="/doctors-hero.webp" decoding="async" alt=""/>
     <div className="doctors-hero-text"><h1>Find the Right Doctor for You</h1><p>Explore healthcare professionals, learn about their qualifications, and connect with them directly.</p></div></div>
    <div className="doctor-filters">
     <input placeholder="🔍 Search doctors by name..." value={q} onChange={e=>setQ(e.target.value)}/>
     <select value={specialty} onChange={e=>setSpecialty(e.target.value)} aria-label="Specialty"><option value="">All Specialties</option>{options(d=>d.specialty).map(x=><option key={x}>{x}</option>)}</select>
     <select value={city} onChange={e=>setCity(e.target.value)} aria-label="Location"><option value="">All Locations</option>{options(d=>`${d.city},${d.country}`).map(x=><option key={x}>{x}</option>)}</select>
     <select value={years} onChange={e=>setYears(Number(e.target.value))} aria-label="Experience"><option value={0}>Any Experience</option><option value={3}>3+ Years</option><option value={5}>5+ Years</option><option value={10}>10+ Years</option></select>
     <select value={language} onChange={e=>setLanguage(e.target.value)} aria-label="Language"><option value="">All Languages</option>{options(d=>d.languages).map(x=><option key={x}>{x}</option>)}</select>
     <select value={sort} onChange={e=>setSort(e.target.value)} aria-label="Sort"><option value="">Sort by: Recommended</option><option value="years">Most experience</option><option value="name">Name</option></select></div>
    {error&&!showForm&&<p className="note bad" role="alert">{error}</p>}
    {match&&<article className="featured-doctor"><span className="featured-tag">★ Featured Doctor</span>
     <div className="doctor-col1"><img className="doctor-photo" src="/dr-shoaib.webp" loading="lazy" decoding="async" alt="Dr. Shoaib Akhtar"/>
     <div className="doctor-info"><h2>Dr. SHOAIB AKHTAR <span className="verified-badge">✔</span></h2>
      <span className="spec-pill">♥ Child and Family Physician</span>
      <p>🎓 MBBS, RMP</p>
      <p>🌐 English, Urdu, Saraiki</p>
      <p>📍 Pakistan</p>
      <p className="doctor-bio">Trusted care for children and families.</p></div></div>
     <div className="doctor-center"><p>🛡 Verified Doctor</p><p>🪪 PMDC # 947548-01-M</p><p>⭐ 3 Years Experience</p>
      <button className="auth-submit" onClick={()=>setProfile(match)}>View Full Profile →</button></div>
     <div className="doctor-actions">
      <a className="whatsapp-btn" href="https://wa.me/923156772735" target="_blank" rel="noreferrer"><WA/> Chat on WhatsApp</a>
      <a className="call-btn" href="tel:+923156772735"><PH/> Call Now</a></div>
     <div className="heart-box"><span className="pulse-ring"/><span className="pulse-ring r2"/><svg className="premium-heart" viewBox="0 0 200 180" aria-hidden="true"><defs><linearGradient id="ph" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#67e8f9"/><stop offset=".45" stopColor="#38bdf8"/><stop offset=".75" stopColor="#818cf8"/><stop offset="1" stopColor="#e879f9"/></linearGradient><radialGradient id="phg" cx=".35" cy=".3" r=".9"><stop offset="0" stopColor="#ffffff" stopOpacity=".85"/><stop offset=".45" stopColor="#7dd3fc" stopOpacity=".35"/><stop offset="1" stopColor="#7c3aed" stopOpacity=".12"/></radialGradient></defs><path d="M100 162 C42 122 22 92 22 60 C22 34 40 18 62 18 C80 18 95 30 100 46 C105 30 120 18 138 18 C160 18 178 34 178 60 C178 92 158 122 100 162 Z" fill="url(#phg)" stroke="url(#ph)" strokeWidth="4"/><ellipse cx="66" cy="52" rx="20" ry="12" fill="#ffffff" opacity=".35" transform="rotate(-24 66 52)"/><polyline className="heart-ecg" points="30,92 66,92 78,68 94,118 108,82 116,92 170,92" fill="none" stroke="#a5f3fc" strokeWidth="4.5" strokeLinejoin="round" strokeLinecap="round"/></svg></div>
    </article>}
    {doctors.length>0&&!match&&!joined.length&&<p className="empty-note">No doctor found. Try another name.</p>}
    <div className="doctor-grid">
     {joined.map(d=><article key={d.id} className="doctor-card join-mini">{d.photo_url?<img className="doctor-face" src={fileUrl(d.photo_url)} alt=""/>:<span className="join-icon">👨‍⚕️</span>}
       <span className="verified-pill">✔ Verified</span>
       <h3>{d.full_name}</h3><p className="spec-text">{d.specialty}</p>
       <p>🎓 {d.qualifications} · ⭐ {d.experience_years} Years</p><p>📍 {d.city||d.country}</p>
       <div className="doctor-card-actions"><button className="auth-submit" onClick={()=>setProfile(d)}>View Profile →</button>
       {d.whatsapp&&<a className="icon-btn wa" href={"https://wa.me/"+d.whatsapp} target="_blank" rel="noreferrer" aria-label="WhatsApp"><WA/></a>}
       {d.mobile&&<a className="icon-btn call" href={"tel:"+d.mobile} aria-label="Call"><PH/></a>}</div></article>)}
     <article className="doctor-card join-mini"><span className="join-icon">👨‍⚕️+</span><h3>Join as a Doctor</h3>
      <p>Share your expertise and help more people.</p>
      <button className="auth-submit" onClick={()=>setShowForm(true)}>Add Doctor Profile →</button></article>
    </div>
    {pending&&<section className="admin-review"><h2>Doctor Verification Review</h2>
     {pending.length===0?<p>No profiles waiting for review.</p>:pending.map((d:any)=>
      <article key={d.id} className="admin-row"><span><b>{d.full_name}</b> · {d.specialty} · {d.qualifications} · {d.registration}</span>
       <button className="auth-submit" onClick={()=>review(d.id,"approve")}>Approve</button>
       <button className="link-btn" onClick={()=>review(d.id,"reject")}>Reject</button></article>)}
    </section>}
    <svg className="ecg-line" viewBox="0 0 1200 40" preserveAspectRatio="none"><polyline points="0,20 300,20 320,8 340,32 360,20 800,20 820,8 840,32 860,20 1200,20"/></svg>
   </section>
  </div>
  {profile&&<div className="overlay" role="dialog" aria-modal="true" onClick={()=>setProfile(null)}><article className="profile-modal" onClick={e=>e.stopPropagation()}>{profile.photo_url&&<img src={fileUrl(profile.photo_url)} alt={profile.full_name}/>}
   <h2>{profile.full_name} ✔</h2><p><b>{profile.specialty}</b></p><p>{[profile.qualifications,profile.registration].filter(Boolean).join(" · ")}</p><p>{profile.experience_years} Years Experience · Verified Doctor</p>
   {[profile.university,profile.clinic,[profile.city,profile.country].filter(Boolean).join(", "),profile.languages,profile.bio].filter(Boolean).map((x:string)=><p key={x}>{x}</p>)}
   {profile.whatsapp&&<a className="whatsapp-btn" href={"https://wa.me/"+profile.whatsapp} target="_blank" rel="noreferrer"><WA/> Chat on WhatsApp</a>}
   {profile.mobile&&<a className="call-btn" href={"tel:"+profile.mobile}><PH/> {profile.mobile}</a>}
   <button className="auth-submit" onClick={()=>setProfile(null)}>Close</button></article></div>}
  {showForm&&<div className="overlay" role="dialog"><article className="profile-modal">
   {submitted?<><h2>✅ Profile Submitted</h2><p>Status: <b>Pending Verification</b>. Our team will check your credentials before your profile appears.</p>{error&&<p className="note bad">{error}</p>}</>:
   <form onSubmit={submit}><h2>Join as a Doctor</h2>
    <input required name="full_name" minLength={2} placeholder="Full name"/><input required name="specialty" placeholder="Medical specialty"/>
    <input required name="qualifications" placeholder="Qualifications (MBBS...)"/><input name="university" placeholder="University / institution"/>
    <input required type="number" min="0" name="experience_years" max="70" placeholder="Years of experience"/>
    <input name="languages" placeholder="Languages spoken"/><input name="clinic" placeholder="Clinic / hospital"/><input name="city" placeholder="City"/>
    <input required name="mobile" placeholder="Mobile number"/><input required name="whatsapp" placeholder="WhatsApp number"/>
    <input required name="registration" placeholder="Registration / license number"/>
    <label>Profile photo (JPG, PNG or WebP, up to 3 MB)<input type="file" name="photo" accept="image/jpeg,image/png,image/webp"/></label>
    {error&&<p className="note bad" role="alert">{error}</p>}
    <button className="auth-submit" type="submit" disabled={busy}>{busy?"Sending…":"Submit for Verification"}</button></form>}
   <button className="link-btn" onClick={()=>{setShowForm(false);setSubmitted(false)}}>Close</button></article></div>}
 </main>;
}
