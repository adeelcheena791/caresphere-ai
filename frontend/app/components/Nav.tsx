"use client";
import {useEffect,useState} from "react";
const links=[["home","Home"],["about","About"]];
export default function Nav(){
 const [active,setActive]=useState("home");
 useEffect(()=>{
  const obs=new IntersectionObserver(es=>{es.forEach(e=>{if(e.isIntersecting)setActive(e.target.id)})},{rootMargin:"-40% 0px -55% 0px"});
  links.forEach(([id])=>{const el=document.getElementById(id); if(el)obs.observe(el)});
  return ()=>obs.disconnect();
 },[]);
 const go=(e:React.MouseEvent,id:string)=>{
  e.preventDefault(); setActive(id);
  history.pushState(null,"",id==="home"?"/":`/#${id}`);
  if(id==="home"){window.scrollTo(0,0);return;}
  const el=document.getElementById(id); if(el)window.scrollTo(0,el.offsetTop-58);
 };
 return <nav aria-label="Main">{links.map(([id,label])=><a key={id} href={id==="home"?"/":`#${id}`} className={active===id?"active":""} onClick={e=>go(e,id)}>{label}</a>)}</nav>;
}
