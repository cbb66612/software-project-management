/* Load generated project outputs instead of using only demo constants. */
Promise.all(['data/overview.json','data/risk_watchlist.json','data/model_metrics.json'].map(x=>fetch(x).then(r=>r.json()))).then(([o,risk,metrics])=>{
 const cards=document.querySelectorAll('#overview .metrics b');
 if(cards.length>=4){cards[0].textContent=Number(o.stocks).toLocaleString();cards[1].textContent=(Number(o.valid_records)/1e4).toFixed(1)+' 万';cards[2].textContent=Number(o.trading_days).toLocaleString();cards[3].textContent=`${String(o.first_trade_date).slice(0,4)}—${String(o.last_trade_date).slice(0,4)}`}
 document.querySelector('#riskRows').innerHTML=risk.map(x=>{const high=x.risk_level==='高风险';return `<tr><td>${x.stock_code}</td><td class="${high?'risk-high':'risk-mid'}">${x.risk_level}</td><td>${Number(x.daily_volatility_pct).toFixed(2)}</td><td>${Number(x.mean_turnover_pct).toFixed(2)}</td><td>${high?'建议优先了解波动原因':'建议结合基本面进一步观察'}</td></tr>`}).join('');
 const pcs=document.querySelectorAll('#prediction .metrics b');const lr=metrics.find(x=>x.model==='linear_regression');if(lr&&pcs.length>=3){pcs[0].textContent=Number(lr.mae).toFixed(3);pcs[1].textContent=Number(lr.rmse).toFixed(3);pcs[2].textContent=Number(lr.r2).toFixed(3)}
}).catch(()=>console.warn('请通过本地服务器打开平台以加载真实结果数据。'));
