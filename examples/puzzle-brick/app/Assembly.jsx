'use client';
import { useState } from 'react';

// Schematic, not a manufacturer's section or a dimensioned drawing.
function Brick({x,y}) {
  return <g transform={`translate(${x} ${y})`} stroke="#642912" strokeWidth="1" strokeLinejoin="round">
    <path fill="#ad4425" d="M0 0l180 68v72L0 72Z"/>
    <path fill="#752914" d="M180 68l90-34v72l-90 34Z"/>
    <path fill="#ed8957" d="M0 0l90-34 180 68-90 34Z"/>
    {[45,135].map(i => <g key={i} transform={`translate(${i+45} ${i*34/90-17})`}>
      <path d="M-32 -14v14a32 13 0 0 0 64 0v-14" fill="#b74925"/>
      <ellipse cy="-14" rx="32" ry="13" fill="#ffa777"/>
      <ellipse cy="-14" rx="20" ry="8" fill="#5d2112"/>
    </g>)}
  </g>;
}

export default function Panel(){return <><Assembly/><Calculator/></>} function Calculator(){
  const [width,setWidth] = useState(5);
  const [height,setHeight] = useState(3);
  const [openings,setOpenings] = useState(1);
  const [density,setDensity] = useState(15);
  const [waste,setWaste] = useState(10);
  const toPersian = n => String(n).replace(/\d/g, d => '۰۱۲۳۴۵۶۷۸۹'[d]);
  const area = width * height;
  const valid = width > 0 && height > 0 && density > 0 && openings >= 0 && openings < area && waste >= 0;
  const result = valid ? Math.ceil((area - openings) * density * (100 + waste) / 100) : null;
  const reset = () => { setWidth(5); setHeight(3); setOpenings(1); setDensity(15); setWaste(10); };
  return <section id="estimate">
    <label>عرض <input type="number" value={width} onChange={e=>setWidth(Number(e.target.value))}/></label>
    <label>ارتفاع <input type="number" value={height} onChange={e=>setHeight(Number(e.target.value))}/></label>
    <label>بازشوها <input type="number" value={openings} onChange={e=>setOpenings(Number(e.target.value))}/></label>
    <label>تراکم <input type="number" value={density} onChange={e=>setDensity(Number(e.target.value))}/></label>
    <label>پرت <input type="number" value={waste} onChange={e=>setWaste(Number(e.target.value))}/></label>
    <p>{result !== null ? toPersian(result) : 'نامعتبر'}</p>
    <button onClick={reset}>بازنشانی</button>
  </section>;
} function Assembly() {
  const [joined,setJoined] = useState(false);
  return <figure>
    <svg viewBox="0 0 560 435" role="img" aria-label="طرح شماتیک قرارگیری یک آجر روی بند بین دو آجر رج زیرین">
      <path d="M20 297l395 149M40 168l490 185M146 381l381-144" stroke="#b9ac99" fill="none"/>
      <Brick x={53} y={210}/><Brick x={235} y={279}/>
      <path d="M234 150v84m90-53v84" stroke="#57250e" strokeDasharray="5 5"/>
      <g className={joined?'joined':'air'}><Brick x={144} y={69}/></g>
    </svg>
    <figcaption><span>طرح شماتیک اتصال</span><button aria-pressed={joined} onClick={()=>setJoined(!joined)}>{joined?'جدا کردن رج‌ها ↑':'جا زدن آجر ↓'}</button></figcaption>
  </figure>;
}
