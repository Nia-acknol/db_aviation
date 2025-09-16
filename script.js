// ----- Onglets -----
function showTab(name, btn){
  document.querySelectorAll('.tab').forEach(d=>d.style.display='none');
  document.getElementById(name).style.display='block';
  document.querySelectorAll('.tabs button').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
}

// ======== Données simulées ========
let employees = [], flights = [], roles = [], airports = [], 
    contracts = [], clients = [], invoices = [], crew = [], stock = [];

let idCounters = {
  employees: 1, flights: 1, roles: 1, airports: 1,
  contracts: 1, clients: 1, invoices: 1, crew: 1, stock: 1
};

// ========================================================
// ==================== EMPLOYES ==========================
// ========================================================
function loadEmployees(){
  let html = '<table><tr><th>ID</th><th>Prénom</th><th>Nom</th><th>Rôle</th><th>Base</th><th>Actions</th></tr>';
  employees.forEach(e=>{
    html += `<tr>
      <td>${e.id}</td><td>${e.first}</td><td>${e.last}</td>
      <td>${e.role}</td><td>${e.base}</td>
      <td>
        <button onclick="editEmployee(${e.id})">✏️</button>
        <button onclick="deleteEmployee(${e.id})">🗑️</button>
      </td>
    </tr>`;
  });
  html += '</table>';
  document.getElementById('employeesTable').innerHTML = html;
}
function submitEmployee(){
  const id = document.getElementById('empId').value;
  const emp = {
    id: id ? parseInt(id) : idCounters.employees++,
    first: document.getElementById('empFirst').value,
    last: document.getElementById('empLast').value,
    role: document.getElementById('empRole').value,
    base: document.getElementById('empBase').value
  };
  if(id){ employees[employees.findIndex(e=>e.id==id)] = emp; }
  else { employees.push(emp); }
  document.getElementById('empId').value='';
  document.getElementById('empFirst').value='';
  document.getElementById('empLast').value='';
  document.getElementById('empRole').value='';
  document.getElementById('empBase').value='';
  loadEmployees();
}
function editEmployee(id){ const e=employees.find(e=>e.id==id);
  document.getElementById('empId').value=e.id;
  document.getElementById('empFirst').value=e.first;
  document.getElementById('empLast').value=e.last;
  document.getElementById('empRole').value=e.role;
  document.getElementById('empBase').value=e.base;
}
function deleteEmployee(id){ if(confirm("Supprimer ?")){ employees=employees.filter(e=>e.id!=id); loadEmployees(); } }

// ========================================================
// ==================== VOLS ==============================
// ========================================================
function loadFlights(){
  let html = '<table><tr><th>ID</th><th>Code</th><th>Origine</th><th>Destination</th><th>Actions</th></tr>';
  flights.forEach(f=>{
    html += `<tr>
      <td>${f.id}</td><td>${f.code}</td><td>${f.origin}</td><td>${f.dest}</td>
      <td><button onclick="deleteFlight(${f.id})">🗑️</button></td>
    </tr>`;
  });
  html += '</table>';
  document.getElementById('flightsTable').innerHTML = html;
}
function addFlight(){
  flights.push({
    id:idCounters.flights++,
    code:document.getElementById('flightCode').value,
    origin:document.getElementById('flightOrigin').value,
    dest:document.getElementById('flightDest').value
  });
  document.getElementById('flightCode').value='';
  document.getElementById('flightOrigin').value='';
  document.getElementById('flightDest').value='';
  loadFlights();
}
function deleteFlight(id){ if(confirm("Supprimer ?")){ flights=flights.filter(f=>f.id!=id); loadFlights(); } }

// ========================================================
// ==================== ROLES =============================
// ========================================================
function loadRoles(){
  let html='<table><tr><th>ID</th><th>Nom</th><th>Actions</th></tr>';
  roles.forEach(r=>{
    html+=`<tr><td>${r.id}</td><td>${r.name}</td>
      <td><button onclick="deleteRole(${r.id})">🗑️</button></td></tr>`;
  });
  html+='</table>'; document.getElementById('rolesTable').innerHTML=html;
}
function addRole(){
  roles.push({id:idCounters.roles++,name:document.getElementById('roleName').value});
  document.getElementById('roleName').value=''; loadRoles();
}
function deleteRole(id){ if(confirm("Supprimer ?")){ roles=roles.filter(r=>r.id!=id); loadRoles(); } }

// ========================================================
// ==================== AEROPORTS =========================
// ========================================================
function loadAirports(){
  let html='<table><tr><th>ID</th><th>Nom</th><th>Ville</th><th>Pays</th><th>Actions</th></tr>';
  airports.forEach(a=>{
    html+=`<tr><td>${a.id}</td><td>${a.name}</td><td>${a.city}</td><td>${a.country}</td>
    <td><button onclick="deleteAirport(${a.id})">🗑️</button></td></tr>`;
  });
  html+='</table>'; document.getElementById('airportsTable').innerHTML=html;
}
function addAirport(){
  airports.push({
    id:idCounters.airports++,
    name:document.getElementById('airportName').value,
    city:document.getElementById('airportCity').value,
    country:document.getElementById('airportCountry').value
  });
  document.getElementById('airportName').value='';
  document.getElementById('airportCity').value='';
  document.getElementById('airportCountry').value='';
  loadAirports();
}
function deleteAirport(id){ if(confirm("Supprimer ?")){ airports=airports.filter(a=>a.id!=id); loadAirports(); } }

// ========================================================
// ==================== CONTRATS ==========================
// ========================================================
function loadContracts(){
  let html='<table><tr><th>ID</th><th>Client</th><th>Détails</th><th>Actions</th></tr>';
  contracts.forEach(c=>{
    html+=`<tr><td>${c.id}</td><td>${c.client}</td><td>${c.details}</td>
    <td><button onclick="deleteContract(${c.id})">🗑️</button></td></tr>`;
  });
  html+='</table>'; document.getElementById('contractsTable').innerHTML=html;
}
function addContract(){
  contracts.push({
    id:idCounters.contracts++,
    client:document.getElementById('contractClient').value,
    details:document.getElementById('contractDetails').value
  });
  document.getElementById('contractClient').value='';
  document.getElementById('contractDetails').value='';
  loadContracts();
}
function deleteContract(id){ if(confirm("Supprimer ?")){ contracts=contracts.filter(c=>c.id!=id); loadContracts(); } }

// ========================================================
// ==================== CLIENTS ===========================
// ========================================================
function loadClients(){
  let html='<table><tr><th>ID</th><th>Nom</th><th>Email</th><th>Actions</th></tr>';
  clients.forEach(c=>{
    html+=`<tr><td>${c.id}</td><td>${c.name}</td><td>${c.email}</td>
    <td><button onclick="deleteClient(${c.id})">🗑️</button></td></tr>`;
  });
  html+='</table>'; document.getElementById('clientsTable').innerHTML=html;
}
function addClient(){
  clients.push({
    id:idCounters.clients++,
    name:document.getElementById('clientName').value,
    email:document.getElementById('clientEmail').value
  });
  document.getElementById('clientName').value='';
  document.getElementById('clientEmail').value='';
  loadClients();
}
function deleteClient(id){ if(confirm("Supprimer ?")){ clients=clients.filter(c=>c.id!=id); loadClients(); } }

// ========================================================
// ==================== FACTURES ==========================
// ========================================================
function loadInvoices(){
  let html='<table><tr><th>ID</th><th>Client</th><th>Montant</th><th>Status</th><th>Actions</th></tr>';
  invoices.forEach(i=>{
    html+=`<tr><td>${i.id}</td><td>${i.client}</td><td>${i.amount}</td><td>${i.status}</td>
    <td><button onclick="deleteInvoice(${i.id})">🗑️</button></td></tr>`;
  });
  html+='</table>'; document.getElementById('invoicesTable').innerHTML=html;
}
function addInvoice(){
  invoices.push({
    id:idCounters.invoices++,
    client:document.getElementById('invoiceClient').value,
    amount:document.getElementById('invoiceAmount').value,
    status:document.getElementById('invoiceStatus').value
  });
  document.getElementById('invoiceClient').value='';
  document.getElementById('invoiceAmount').value='';
  document.getElementById('invoiceStatus').value='';
  loadInvoices();
}
function deleteInvoice(id){ if(confirm("Supprimer ?")){ invoices=invoices.filter(i=>i.id!=id); loadInvoices(); } }

// ========================================================
// ==================== EQUIPAGE ==========================
// ========================================================
function loadCrew(){
  let html='<table><tr><th>ID</th><th>Nom</th><th>Rôle</th><th>Actions</th></tr>';
  crew.forEach(c=>{
    html+=`<tr><td>${c.id}</td><td>${c.name}</td><td>${c.role}</td>
    <td><button onclick="deleteCrew(${c.id})">🗑️</button></td></tr>`;
  });
  html+='</table>'; document.getElementById('crewTable').innerHTML=html;
}
function addCrew(){
  crew.push({
    id:idCounters.crew++,
    name:document.getElementById('crewName').value,
    role:document.getElementById('crewRole').value
  });
  document.getElementById('crewName').value='';
  document.getElementById('crewRole').value='';
  loadCrew();
}
function deleteCrew(id){ if(confirm("Supprimer ?")){ crew=crew.filter(c=>c.id!=id); loadCrew(); } }

// ========================================================
// ==================== STOCK =============================
// ========================================================
function loadStock(){
  let html='<table><tr><th>ID</th><th>Nom</th><th>Quantité</th><th>Maintenance</th><th>Actions</th></tr>';
  stock.forEach(s=>{
    html+=`<tr><td>${s.id}</td><td>${s.name}</td><td>${s.qty}</td><td>${s.maint}</td>
    <td><button onclick="deleteStock(${s.id})">🗑️</button></td></tr>`;
  });
  html+='</table>'; document.getElementById('stockTable').innerHTML=html;
}
function addStock(){
  stock.push({
    id:idCounters.stock++,
    name:document.getElementById('stockName').value,
    qty:document.getElementById('stockQty').value,
    maint:document.getElementById('stockMaint').value
  });
  document.getElementById('stockName').value='';
  document.getElementById('stockQty').value='';
  document.getElementById('stockMaint').value='';
  loadStock();
}
function deleteStock(id){ if(confirm("Supprimer ?")){ stock=stock.filter(s=>s.id!=id); loadStock(); } }

// ========================================================
// ====== INITIAL LOAD (affiche les tableaux vides) =======
loadEmployees(); loadFlights(); loadRoles(); loadAirports();
loadContracts(); loadClients(); loadInvoices(); loadCrew(); loadStock();
