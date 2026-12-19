const $ = id => document.getElementById(id);
const iso = d => [d.getFullYear(), String(d.getMonth()+1).padStart(2,'0'), String(d.getDate()).padStart(2,'0')].join('-');
const local = s => new Date(s+'T12:00:00');
const plus = (s,n) => {const d=local(s);d.setDate(d.getDate()+n);return iso(d)};
const fmt = (s,opt={month:'short',day:'numeric'}) => local(s).toLocaleDateString('en-GB',opt);
const today = iso(new Date());
const long = {weekday:'short',day:'numeric',month:'short',year:'numeric'};
$('today').textContent=fmt(today,long);
let goals=[], current=null, day=today, busy=false;
const node=(name,text)=>{const e=document.createElement(name);e.textContent=text;return e};
function button(text,fn){
  const b=node('button',text);b.type='button';b.onclick=fn;return b;
}
async function api(path,method='GET',body){
  const res=await fetch('/api/'+path,{method,headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  if(!res.ok) throw Error((await res.json().catch(()=>({}))).error || 'Server unavailable. Refresh to retry.');
  return res.status===204 ? null : res.json();
}
async function save(path,method,body,after){
  if(busy)return;
  busy=true;
  $('error').hidden=true;
  try{
    if(path){const result=await api(path,method,body);after?.(result)}
    goals=await api('goals');
  }catch(e){
    if($('modal').open) $('length').textContent=e.message;
    else {$('error').textContent=e.message+' Refresh to check saved changes.';$('error').hidden=false}
  }finally{busy=false;render()}
}
const completed=tasks=>tasks.filter(t=>t.done).length;
function select(g){
  current=g.id;
  day=today>=g.starts&&today<=g.ends?today:g.starts;
  $('title').value='';render();
}
function render(){
  const g=goals.find(x=>x.id===current)||goals[0];
  $('plan').hidden=!g;$('empty').hidden=!!g;
  $('goals').replaceChildren();
  if(!g)return;
  current=g.id;
  if(day<g.starts||day>g.ends)day=g.starts;
  for(const item of goals){
    const b=button(item.name,()=>select(item));
    b.append(node('small',completed(item.tasks)+' / '+item.tasks.length+' tasks'));
    if(g===item)b.className='selected';
    $('goals').append(b);
  }
  $('name').textContent=g.name;
  const days=Math.round((local(g.ends)-local(g.starts))/86400000)+1;
  $('range').textContent=fmt(g.starts)+' – '+fmt(g.ends,{month:'short',day:'numeric',year:'numeric'})+' · '+days+(days===1?' day':' days');
  const done=completed(g.tasks), pct=g.tasks.length?Math.round(done*100/g.tasks.length):0;
  $('bar').value=pct;$('percent').textContent=pct+'%';
  $('days').replaceChildren();
  let planned=0;
  for(let i=0;i<days;i++){
    const d=plus(g.starts,i),list=g.tasks.filter(t=>t.day===d);
    const status=!list.length?'':completed(list)===list.length?'done':'planned';
    if(list.length)planned++;
    const b=button('',()=>{day=d;$('title').value='';render()});
    b.append(node('small',d===today?'Today':fmt(d,{weekday:'short'})),node('span',d.slice(-2)),node('small',status==='done'?'✓':status?'•':'○'));
    b.className=status+(day===d?' selected':'');
    b.setAttribute('aria-label',fmt(d,long)+' '+completed(list)+' of '+list.length+' tasks done');
    b.setAttribute('aria-pressed',String(day===d));$('days').append(b);
  }
  $('summary').textContent=done+' / '+g.tasks.length+' tasks done · '+planned+' / '+days+' days planned';
  $('date').textContent=fmt(day,long);
  $('jump').hidden=today<g.starts||today>g.ends||day===today;
  $('jump').onclick=()=>select(g);
  const list=g.tasks.filter(t=>t.day===day);
  $('count').textContent=list.length?completed(list)+' of '+list.length+' done':'No tasks planned for this day.';
  $('tasks').replaceChildren();
  for(const t of list){
    const li=node('li',''),check=node('input',''),path='tasks/'+t.id;
    check.type='checkbox';check.checked=t.done;check.setAttribute('aria-label',t.title);
    check.onchange=()=>save(path,'PATCH',{done:check.checked});
    const edit=button('Edit',()=>{const v=prompt('Edit task',t.title);if(v?.trim())save(path,'PATCH',{title:v})});
    const del=button('×',()=>{if(confirm('Delete this task?'))save(path,'DELETE')});
    del.setAttribute('aria-label','Delete task');
    li.append(check,node('span',t.title),edit,del);$('tasks').append(li);
  }
}
$('add').onsubmit=e=>{
  e.preventDefault();
  const input=$('title'), title=input.value;
  if(title.trim())save('goals/'+current+'/tasks','POST',{day,title},()=>{if(input.value===title)input.value='';input.focus()});
};
$('remove').onclick=()=>{if(confirm('Delete this goal and all its tasks?'))save('goals/'+current,'DELETE')};
function duration(){
  const s=$('start').value,end=$('end');
  if(!s)return;
  end.min=s;end.max=plus(s,29);
  const n=Math.round((local(end.value)-local(s))/86400000)+1;
  $('length').textContent=n>=1&&n<=30?n+(n===1?' day':' days')+' including both dates':'Choose 1–30 days.';
}
$('start').onchange=()=>{if($('start').value)$('end').value=plus($('start').value,29);duration()};
$('end').onchange=duration;
$('new').onclick=$('first').onclick=()=>{
  $('create').reset();$('start').value=today;$('start').onchange();$('modal').showModal();
};
$('close').onclick=()=>$('modal').close();
$('create').onsubmit=e=>{
  e.preventDefault();
  const starts=$('start').value;
  save('goals','POST',{name:$('goal').value,starts,ends:$('end').value},g=>{
    current=g.id;day=starts;$('title').value='';$('modal').close();
  });
};
save();
