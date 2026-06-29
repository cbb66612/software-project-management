// Fix: the returns data array in app.js shares a name with the canvas id.
window.addEventListener('load', () => {
  const canvas = document.getElementById('returns');
  if (!canvas || !window.Chart) return;
  const years = [2015,2016,2017,2018,2019,2020,2021,2022,2023,2024,2025];
  const values = [.328,.033,.015,-.120,.138,.141,.171,-.022,.046,.059,.158];
  new Chart(canvas, {type:'bar',data:{labels:years,datasets:[{label:'平均日收益率（%）',data:values,backgroundColor:values.map(v=>v<0?'#db5a5a':'#31a47e'),borderRadius:4}]},options:{responsive:true,plugins:{legend:{display:false}},scales:{y:{grid:{color:'#edf1f6'},ticks:{font:{size:11}}},x:{grid:{display:false},ticks:{font:{size:11}}}}}});
});
