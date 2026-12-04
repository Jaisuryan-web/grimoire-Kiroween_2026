import { useEffect, useRef } from 'react';

export function NeuralBackground() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let w = 0, h = 0, raf = 0, last = 0;
    let pointer = { x: -1000, y: -1000 };
    let nodes: {x:number;y:number;vx:number;vy:number;violet:boolean}[] = [];
    const draw = (time: number) => {
      const dt = motion.matches ? 0 : Math.min((time-last)/16.67, 2);
      last = time;
      ctx.clearRect(0,0,w,h);
      for (const p of nodes) {
        p.x += p.vx*dt; p.y += p.vy*dt;
        if(p.x<0||p.x>w){p.vx*=-1;p.x=Math.max(0,Math.min(w,p.x));}
        if(p.y<0||p.y>h){p.vy*=-1;p.y=Math.max(0,Math.min(h,p.y));}
      }
      for(let i=0;i<nodes.length;i++){
        const p=nodes[i];
        for(let j=i+1;j<nodes.length;j++){
          const q=nodes[j], d=Math.hypot(p.x-q.x,p.y-q.y);
          if(d<135){ctx.strokeStyle=`rgba(134,239,172,${(1-d/135)*.32})`;ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(q.x,q.y);ctx.stroke();}
        }
        const d=Math.hypot(p.x-pointer.x,p.y-pointer.y);
        if(!motion.matches&&d<155){ctx.strokeStyle=`rgba(167,139,250,${(1-d/155)*.55})`;ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(pointer.x,pointer.y);ctx.stroke();}
        ctx.fillStyle=p.violet?'#a78bfa':'#86efac';ctx.globalAlpha=.65;ctx.beginPath();ctx.arc(p.x,p.y,p.violet?2:1.5,0,Math.PI*2);ctx.fill();ctx.globalAlpha=1;
      }
    };
    const loop=(t:number)=>{draw(t);raf=requestAnimationFrame(loop);};
    const restart=()=>{cancelAnimationFrame(raf);last=performance.now();draw(last);if(!motion.matches&&!document.hidden)raf=requestAnimationFrame(loop);};
    const resize=()=>{w=canvas.clientWidth;h=canvas.clientHeight;const dpr=Math.min(window.devicePixelRatio||1,2);canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);nodes=Array.from({length:Math.min(80,Math.max(22,Math.round(w*h/9500)))},(_,i)=>({x:Math.random()*w,y:Math.random()*h,vx:(Math.random()-.5)*.42,vy:(Math.random()-.5)*.42,violet:i%5===0}));restart();};
    const move=(e:PointerEvent)=>{if(e.pointerType==='touch')return;const r=canvas.getBoundingClientRect();pointer={x:e.clientX-r.left,y:e.clientY-r.top};};
    const leave=()=>{pointer={x:-1000,y:-1000};};
    const parent=canvas.parentElement;
    const observer=new ResizeObserver(resize);observer.observe(canvas);
    parent?.addEventListener('pointermove',move);parent?.addEventListener('pointerleave',leave);
    motion.addEventListener('change',restart);document.addEventListener('visibilitychange',restart);resize();
    return()=>{cancelAnimationFrame(raf);observer.disconnect();parent?.removeEventListener('pointermove',move);parent?.removeEventListener('pointerleave',leave);motion.removeEventListener('change',restart);document.removeEventListener('visibilitychange',restart);};
  },[]);
  return <canvas ref={ref} className="neural-canvas" aria-hidden="true"/>;
}
