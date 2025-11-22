async function fetchSlots(){
  const dateInput = document.getElementById('date-input');
  const timeSelect = document.getElementById('time-select');
  if(!dateInput) return;
  const date = dateInput.value;
  timeSelect.innerHTML = '<option>Loading...</option>';
  try{
    const resp = await fetch(`/api/slots?date=${date}`);
    const j = await resp.json();
    if(j.slots && j.slots.length){
      timeSelect.innerHTML = '';
      j.slots.forEach(s=>{
        const opt = document.createElement('option'); opt.value = s; opt.textContent = s; timeSelect.appendChild(opt);
      });
    } else {
      timeSelect.innerHTML = '<option value="">No slots available</option>';
    }
  }catch(e){
    timeSelect.innerHTML = '<option value="">Error loading</option>';
  }
}

document.addEventListener('change', (e)=>{
  if(e.target && e.target.id==='date-input') fetchSlots();
});

document.addEventListener('submit', async (e)=>{
  if(e.target && e.target.id==='booking-form'){
    e.preventDefault();
    const form = e.target;
    const data = {};
    new FormData(form).forEach((v,k)=>data[k]=v);
    const res = await fetch('/api/book', {
      method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)
    });
    const j = await res.json();
    const out = document.getElementById('booking-result');
    if(j.ok){
      out.innerHTML = '<div class="card"><strong>Booking submitted!</strong><p>Time: '+j.booking.date+' '+j.booking.time+'</p><p>Status: Pending approval</p></div>';
      form.reset();
      fetchSlots();
    } else {
      out.innerHTML = '<div class="card"><strong>Error:</strong> '+(j.error||'Unknown')+'</div>';
    }
  }
});
