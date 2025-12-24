const API_URL = "http://127.0.0.1:5000";

// helpers
const $ = id => document.getElementById(id);
const show = id => {
  document.querySelectorAll('.card').forEach(c => c.classList.add('hidden'));
  const el = $(id);
  if(el) el.classList.remove('hidden');
};
const apiGet = async (path) => {
  const r = await fetch(API_URL + path);
  return await r.json();
};
const apiPost = async (path, body) => {
  const r = await fetch(API_URL + path, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body)
  });
  return await r.json();
};

// nav wiring
window.addEventListener('DOMContentLoaded', () => {
  if($('btnAdmin')) $('btnAdmin').addEventListener('click', () => show('adminLogin'));
  if($('btnDonor')) $('btnDonor').addEventListener('click', () => show('donorAuth'));
  if($('btnNgo')) $('btnNgo').addEventListener('click', () => show('ngoAuth'));
  document.querySelectorAll('[data-target]').forEach(b => b.addEventListener('click', e => {
    e.preventDefault(); show(e.currentTarget.dataset.target);
  }));
  if($('ctaExplore')) $('ctaExplore').addEventListener('click', () => show('donorAuth'));

  // admin buttons
  if($('adminLoginBtn')) $('adminLoginBtn').addEventListener('click', adminLogin);
  if($('adminLogout')) $('adminLogout').addEventListener('click', () => show('home'));

  // donor
  if($('donRegisterBtn')) $('donRegisterBtn').addEventListener('click', donorRegister);
  if($('donLoginBtn')) $('donLoginBtn').addEventListener('click', donorLogin);
  if($('donorLogout')) $('donorLogout').addEventListener('click', () => show('home'));
  if($('donAddBtn')) $('donAddBtn').addEventListener('click', addDonation);
  if($('submitComplaintBtn')) $('submitComplaintBtn').addEventListener('click', submitComplaint);

  // ngo
  if($('ngoRegisterBtn')) $('ngoRegisterBtn').addEventListener('click', ngoRegister);
  if($('ngoLoginBtn')) $('ngoLoginBtn').addEventListener('click', ngoLogin);
  if($('ngoLogout')) $('ngoLogout').addEventListener('click', () => show('home'));
  if($('ngoSubmitComplaintBtn')) $('ngoSubmitComplaintBtn').addEventListener('click', submitComplaint);

  // restore to home initially
  show('home');
});

// ---------------- Admin ----------------
async function adminLogin(){
  const email = $('admin_user').value.trim();
  const password = $('admin_pass').value;
  const res = await apiPost('/admin_login', { email, password });
  if(res.error) return alert(res.error);
  // show admin dashboard
  await loadAdminData();
  show('adminDash');
}

async function loadAdminData(){
  // pending ngos
  const pending = await apiGet('/pending_ngos');
  const ulPending = $('pending_ngos'); ulPending.innerHTML = '';
  if(pending.ngos && pending.ngos.length){
    pending.ngos.forEach(u => {
      const li = document.createElement('li');
      li.innerHTML = `${escapeHtml(u.name)} (${escapeHtml(u.email)})
        <button class="approve" onclick="updateUserStatus(${u.id}, 'approved')">Approve</button>
        <button class="reject" onclick="updateUserStatus(${u.id}, 'rejected')">Reject</button>`;
      ulPending.appendChild(li);
    });
  } else ulPending.innerHTML = '<li><small>No pending NGOs</small></li>';

  // approved ngos
  const approved = await apiGet('/approved_ngos');
  const ulApproved = $('approved_ngos'); ulApproved.innerHTML = '';
  if(approved.ngos && approved.ngos.length){
    approved.ngos.forEach(u => {
      const li = document.createElement('li');
      li.textContent = `${u.name} (${u.email})`;
      ulApproved.appendChild(li);
    });
  } else ulApproved.innerHTML = '<li><small>No approved NGOs</small></li>';

  // all donations
  const allDon = await apiGet('/all_donations');
  const ulDon = $('all_donations'); ulDon.innerHTML = '';
  if(allDon.donations && allDon.donations.length){
    allDon.donations.forEach(d => {
      const li = document.createElement('li');
      li.textContent = `${d.food} (${d.quantity}) — ${d.donor_name || 'Unknown'} — ${d.address || '—'}`;
      ulDon.appendChild(li);
    });
  } else ulDon.innerHTML = '<li><small>No donations</small></li>';

  // requests
  const reqs = await apiGet('/ngo_requests');
  const ulReq = $('ngo_requests'); ulReq.innerHTML = '';
  if(reqs.requests && reqs.requests.length){
    reqs.requests.forEach(r => {
      const li = document.createElement('li');
      li.innerHTML = `<div><strong>${escapeHtml(r.donation_food||'—')}</strong> — ${escapeHtml(r.donor_name||'Unknown')}<br>
                      <small>Requested by: ${escapeHtml(r.ngo_name||'—')} · Status: ${escapeHtml(r.status)}</small></div>
                      <div>
                        <button class="approve" onclick="updateRequestStatus(${r.id}, 'approved')">Approve</button>
                        <button class="reject" onclick="updateRequestStatus(${r.id}, 'rejected')">Reject</button>
                      </div>`;
      ulReq.appendChild(li);
    });
  } else ulReq.innerHTML = '<li><small>No requests</small></li>';

  // complaints
  const comp = await apiGet('/complaints');
  const ulComp = $('complaints'); ulComp.innerHTML = '';
  if(comp.complaints && comp.complaints.length){
    comp.complaints.forEach(c => {
      const li = document.createElement('li');
      li.textContent = `From: ${c.reporter_name || c.user_id} → ${c.type}: ${c.text}`;
      ulComp.appendChild(li);
    });
  } else ulComp.innerHTML = '<li><small>No complaints</small></li>';

  // blocked users
  const blocked = await apiGet('/blocked_users');
  const ulBlocked = $('blocked_users'); ulBlocked.innerHTML = '';
  if(blocked.users && blocked.users.length){
    blocked.users.forEach(u => {
      const li = document.createElement('li');
      li.textContent = `${u.name} (${u.email}) — ${u.role}`;
      ulBlocked.appendChild(li);
    });
  } else ulBlocked.innerHTML = '<li><small>No blocked users</small></li>';
}

window.updateUserStatus = async (user_id, status) => {
  const res = await apiPost('/update_user_status', { user_id, status });
  if(res.message) {
    alert(res.message);
    loadAdminData();
  } else alert(res.error || 'Error');
};

window.updateRequestStatus = async (request_id, status) => {
  const res = await apiPost('/update_request_status', { request_id, status });
  if(res.message){
    alert(res.message);
    loadAdminData();
  } else alert(res.error || 'Error');
};
async function blockUser(email){
  if(!confirm("Block this user?")) return;

  const res = await apiPost('/admin/block_user', { email });
  alert(res.message);
  loadAdminComplaints();
}
async function ignoreComplaint(id){
  const res = await apiPost('/admin/ignore_complaint', {
    complaint_id: id
  });
  alert(res.message);
  loadAdminComplaints();
}

// ---------------- Donor ----------------
async function donorRegister(){
  const name = $('don_reg_name').value.trim();
  const email = $('don_reg_email').value.trim();
  const password = $('don_reg_pass').value;
  const address = $('don_reg_address').value.trim();
  if(!name || !email || !password || !address) return alert('Fill all fields');
  const res = await apiPost('/register', { name, email, password, role: 'donor' });
  if(res.error) return alert(res.error);
  // auto login
  const login = await apiPost('/login', { email, password });
  if(login.error) return alert(login.error);
  window.donor = login.user;
  $('donorLabel').innerText = `Hello, ${window.donor.name}`;
  show('donorDash');
  loadDonorData();
}

async function donorLogin(){
  const email = $('don_login_email').value.trim();
  const password = $('don_login_pass').value;
  if(!email || !password) return alert('Enter credentials');
  const res = await apiPost('/login', { email, password });
  if(res.error) return alert(res.error);
  if(res.user.role !== 'donor') return alert('Not a donor account');
  window.donor = res.user;
  $('donorLabel').innerText = `Hello, ${window.donor.name}`;
  show('donorDash');
  loadDonorData();
}

async function loadDonorData(){
  if(!window.donor) return;
  const res = await apiGet(`/my_donations/${window.donor.id}`);
  const ul = $('my_donations'); ul.innerHTML = '';
  if(res.donations && res.donations.length){
    res.donations.forEach(d => {
      const li = document.createElement('li');
      li.textContent = `${d.food} (${d.quantity}) — ${d.address || '—'}`;
      ul.appendChild(li);
    });
  } else ul.innerHTML = '<li><small>No donations added yet</small></li>';
}

async function addDonation(){
  if(!window.donor) return alert('Login as donor');
  const food = $('don_food').value.trim();
  const qty = $('don_qty').value;
  const address = $('don_address').value.trim();
  if(!food || !qty || !address) return alert('Fill all fields');
  const res = await apiPost('/donate', { donor_id: window.donor.id, food, quantity: qty, address });
  if(res.error) return alert(res.error);
  alert(res.message);
  $('don_food').value = ''; $('don_qty').value = ''; $('don_address').value = '';
  loadDonorData();
}

async function submitComplaint(){
  const type = $('complaint_target_type') ? $('complaint_target_type').value : ($('ngo_complaint_target_type') ? $('ngo_complaint_target_type').value : 'donor');
  const target_email = $('complaint_target_email') ? $('complaint_target_email').value.trim() : ($('ngo_complaint_target_email') ? $('ngo_complaint_target_email').value.trim() : '');
  const text = $('complaint_text') ? $('complaint_text').value.trim() : ($('ngo_complaint_text') ? $('ngo_complaint_text').value.trim() : '');
  const user_id = (window.donor && window.donor.id) || (window.ngo && window.ngo.id) || null;
  if(!target_email || !text) return alert('Fill target and description');
  const res = await apiPost('/complaint', { user_id, target_email, type, text });
  if(res.error) return alert(res.error);
  alert(res.message);
  if($('complaint_target_email')) $('complaint_target_email').value = '';
  if($('complaint_text')) $('complaint_text').value = '';
  if($('ngo_complaint_target_email')) $('ngo_complaint_target_email').value = '';
  if($('ngo_complaint_text')) $('ngo_complaint_text').value = '';
}

// ---------------- NGO ----------------
async function ngoRegister(){
  const name = $('ngo_reg_name').value.trim();
  const email = $('ngo_reg_email').value.trim();
  const password = $('ngo_reg_pass').value;
  const exp = $('ngo_reg_exp').value.trim();
  const area = $('ngo_reg_area').value.trim();
  const fileInput = $('ngo_reg_idfile');

  if(!name || !email || !password || !area) return alert('Fill all fields');

  // read file if present and convert to base64
  let idfile_b64 = null;
  if(fileInput && fileInput.files && fileInput.files[0]){
    const file = fileInput.files[0];
    idfile_b64 = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => {
        // result includes "data:<mime>;base64,<payload>", we keep whole string
        resolve(reader.result);
      };
      reader.onerror = () => reject('File read error');
      reader.readAsDataURL(file);
    }).catch(e => { alert(e); return null; });
  }

  // register with role ngo
  const res = await apiPost('/register', { 
    name, email, password, role: 'ngo',
    experience: exp, area: area, idfile_b64
  });
  if(res.error) return alert(res.error);
  // login
  const login = await apiPost('/login', { email, password });
  if(login.error) return alert(login.error);
  window.ngo = login.user;
  $('ngoLabel').innerText = `${window.ngo.name} (${window.ngo.status})`;
  show('ngoDash');
  loadNgoData();
}
function ignoreComplaint(id) {
    if (!confirm("Ignore this complaint?")) return;

    fetch("http://localhost:5000/ignore_complaint", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ complaint_id: id })
    })
    .then(res => res.json())
    .then(data => {
        alert(data.message || "Complaint ignored");
        loadComplaints(); // reload complaint list
    })
    .catch(err => console.error(err));
}

async function ngoLogin(){
  const email = $('ngo_login_email').value.trim();
  const password = $('ngo_login_pass').value;
  if(!email || !password) return alert('Enter credentials');
  const res = await apiPost('/login', { email, password });
  if(res.error) return alert(res.error);
  if(res.user.role !== 'ngo') return alert('Not an NGO account');
  window.ngo = res.user;
  $('ngoLabel').innerText = `${window.ngo.name} (${window.ngo.status})`;
  show('ngoDash');
  loadNgoData();
}

async function loadNgoData(){
  if(!window.ngo) return;
  // load available donations (backend already excludes ones with non-rejected requests)
  const res = await apiGet('/donations');
  const ul = $('available_donations'); ul.innerHTML = '';
  if(res.donations && res.donations.length){
    res.donations.forEach(d => {
      const li = document.createElement('li');
      li.innerHTML = `${escapeHtml(d.food)} (${d.quantity}) by ${escapeHtml(d.donor_name || 'Unknown')} — ${escapeHtml(d.address || '—')}
        <button class="request" onclick="requestDonation(${d.id})">Request</button>`;
      ul.appendChild(li);
    });
  } else ul.innerHTML = '<li><small>No available donations in your area</small></li>';
  loadNgoRequests();
}

window.requestDonation = async (donation_id) => {
  if(!window.ngo) return alert('Login as NGO');
  const res = await apiPost('/request', { ngo_id: window.ngo.id, donation_id });
  if(res.error) return alert(res.error);
  alert(res.message);
  loadNgoData();
};
async function loadNgoRequests(){
  const res = await apiGet('/ngo_requests');
  const ul = $('ngo_requests_list');
  ul.innerHTML = '';

  const mine = res.requests.filter(r => r.ngo_id === window.ngo.id);

  if(!mine.length){
    ul.innerHTML = '<li><small>No requests yet</small></li>';
    return;
  }

  mine.forEach(r => {
    const li = document.createElement('li');
    li.innerHTML = `
      <div>
        <strong>${r.donation_food}</strong> (${r.donation_quantity})
        <br>
        Status: <b>${r.status}</b>
        <br>
        Request ID: ${r.id}
      </div>
    `;
    ul.appendChild(li);
  });
}
$('submitProofBtn').addEventListener('click', async () => {
  const request_id = $('proof_request_id').value;
  const medium = $('proof_medium').value;
  const link = $('proof_link').value;
  const fileInput = $('proof_file');

  if(!request_id || !medium){
    alert("Fill required fields");
    return;
  }

  let proof_data = '';

  if(medium === 'link'){
    proof_data = link;
  }
  else if(medium === 'image' && fileInput.files[0]){
    const reader = new FileReader();
    reader.onload = async () => {
      const res = await apiPost('/submit_proof', {
        request_id,
        proof_medium: 'image',
        proof_data: reader.result
      });
      alert(res.message || res.error);
      loadNgoRequests();
    };
    reader.readAsDataURL(fileInput.files[0]);
    return;
  }

  const res = await apiPost('/submit_proof', {
    request_id,
    proof_medium: medium,
    proof_data
  });

  alert(res.message || res.error);
  loadNgoRequests();
});
loadComplaints();
// simple escape
function escapeHtml(s){
  if(s===undefined || s===null) return '';
  return String(s).replace(/[&<>"'\/]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;','/':'&#x2F;'})[c]);
}