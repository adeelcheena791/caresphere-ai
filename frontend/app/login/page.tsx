"use client";
import {useEffect,useState} from "react";
import {api,renewSession,saveSession} from "../lib/api";
import {Emergency} from "../components/Sidebar";
import {useRouter} from "next/navigation";
type Mode="login"|"register"|"forgot";
const side=["Home","Dashboard","Ask AI","Speaking Avatar","Gym Coach","My Health","Nearby Care","Doctors","Reports","Library"];
export default function AuthPage(){
 const router=useRouter();
 const [mode,setMode]=useState<Mode>("login");
 const [name,setName]=useState(""); const [email,setEmail]=useState("");
 const [password,setPassword]=useState(""); const [confirm,setConfirm]=useState("");
 const [show,setShow]=useState(false); const [remember,setRemember]=useState(true); const [consent,setConsent]=useState(false);
 const [busy,setBusy]=useState(false); const [error,setError]=useState(""); const [notice,setNotice]=useState("");
 const [emergency,setEmergency]=useState(false); const [lang,setLang]=useState("English");
 const strength=password.length>=12?"Strong":password.length>=8?"Good":password.length?"Weak":"";
 // Only pages of this site, so a link can never send someone elsewhere after signing in.
 const target=()=>{const n=new URLSearchParams(window.location.search).get("next")||"";return /^\/[a-z]+$/.test(n)?n:"/dashboard";};
 useEffect(()=>{const q=new URLSearchParams(window.location.search);if(q.get("new"))setMode("register");if(q.get("forgot"))setMode("forgot");if(q.get("reset"))setNotice("Your password was changed. Please sign in with the new one.");renewSession().then(ok=>{if(ok)router.replace(target());});},[]);
 async function call(path:string,body:object){
  return api(path,{method:"POST",body});
 }
 async function submit(e:React.FormEvent){
  e.preventDefault(); setBusy(true); setError(""); setNotice("");
  try{
   if(mode==="login"){
    const d=await call("/auth/login",{email,password});
    saveSession(d,remember);
    router.push(target());
   }else if(mode==="register"){
    if(password!==confirm)throw new Error("Passwords do not match");
    if(!consent)throw new Error("Please accept Terms and Privacy Policy");
    const d=await call("/auth/register",{email,password,display_name:name,preferred_language:lang==="اردو"?"ur":lang==="हिन्दी"?"hi":"en",consent_prototype:true});
    if(d.access_token){saveSession(d);router.push(target());}
    else{setNotice("Account created. Please sign in.");setMode("login");}
   }else{
    const d=await call("/auth/password-reset/request",{email});
    // Development only, when no email service is set up: open the link directly.
    if(d.dev_only_reset_token){window.location.href="/reset-password#token="+encodeURIComponent(d.dev_only_reset_token);return;}
    setNotice("If this email is registered, a reset link is on its way. It works for 30 minutes. Check your spam folder too.");
   }
  }catch(err){setError(err instanceof Error?err.message:"Request failed");}
  finally{setBusy(false);}
 }
 return <main className="auth-shell"><header className="auth-header"><a className="brand" href="/"><span className="logo">♡<b>+</b></span><span>CareSphere AI<small>Your AI Health Companion</small></span></a><div className="auth-top"><select aria-label="Language" value={lang} onChange={e=>setLang(e.target.value)}><option>English</option><option>اردو</option><option>हिन्दी</option></select><span className="account-icon">👤</span></div></header><div className="auth-body">
  <aside className="auth-side">
   <nav>{side.map((s,i)=><button key={s} disabled={i!==0} className={i===0?"active":""} onClick={()=>router.push("/")}>{s}</button>)}</nav>
   <button className="emergency-btn" onClick={()=>setEmergency(true)}>⚠ Emergency<small>Get Help Now →</small></button>
  </aside>
  <section className="auth-center">
   <div className="auth-visual"><h1>CareSphere <span>AI</span></h1><h2>Your Intelligent Healthcare Companion — Anytime, Anywhere</h2>
   <p>Get trusted health information, medical knowledge and connected healthcare support through one multilingual AI platform.</p>
   <div className="auth-highlights"><article>🌐 Multi-Language Support</article><article>◉ Evidence-Based Information</article><article>✚ AI Health Assistance</article></div></div>
   <div className="ecg" aria-hidden="true">∿∿⌁∿∿⌁∿∿</div>
  </section>
  <section className="auth-panel">
   <div className="auth-tabs"><button className={mode==="login"?"active":""} onClick={()=>setMode("login")}>👤 Login</button><button className={mode==="register"?"active":""} onClick={()=>setMode("register")}>👤+ Register</button></div>
   <h2>{mode==="login"?"Welcome Back":mode==="register"?"Create Your Account":"Reset Your Password"}</h2>
   <p>{mode==="login"?"Sign in to continue your health journey":mode==="register"?"Start your journey with CareSphere AI":"Enter your registered email to receive recovery instructions"}</p>
   <form onSubmit={submit} className="auth-form">
    {mode==="register"&&<><label>Full Name<input value={name} onChange={e=>setName(e.target.value)} required autoComplete="name"/></label>
    </>}
    <label>Email Address<input value={email} onChange={e=>setEmail(e.target.value)} type="email" required autoComplete="email"/></label>
    {mode!=="forgot"&&<label>Password<span className="pass-wrap"><input value={password} onChange={e=>setPassword(e.target.value)} type={show?"text":"password"} required minLength={8} autoComplete={mode==="login"?"current-password":"new-password"}/><button type="button" aria-label="Toggle password visibility" onClick={()=>setShow(!show)}>{show?"🙈":"👁"}</button></span>{mode==="register"&&strength&&<small>Strength: {strength}</small>}</label>}
    {mode==="register"&&<><label>Confirm Password<input value={confirm} onChange={e=>setConfirm(e.target.value)} type={show?"text":"password"} required/></label>
    <label className="check"><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)}/> I accept Terms and Privacy Policy</label></>}
    {mode==="login"&&<div className="auth-row"><label className="check"><input type="checkbox" checked={remember} onChange={e=>setRemember(e.target.checked)}/> Remember Me</label><button type="button" className="link-btn" onClick={()=>setMode("forgot")}>Forgot Password?</button></div>}
    {error&&<p className="error" role="alert">{error}</p>}{notice&&<p className="notice">{notice}</p>}
    <button className="auth-submit" disabled={busy}>{busy?"Please wait…":mode==="login"?"Sign In →":mode==="register"?"Create Account →":"Send Recovery Link →"}</button>
   </form>
   {mode==="login"&&<p>Don't have an account? <button className="link-btn" onClick={()=>setMode("register")}>Create Account</button></p>}
   {mode!=="login"&&<p>Already have an account? <button className="link-btn" onClick={()=>setMode("login")}>Sign In</button></p>}
  </section></div>
  {emergency&&<Emergency onClose={()=>setEmergency(false)}/>}
 </main>;
}
