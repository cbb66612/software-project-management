$ErrorActionPreference='Stop'
$ppt='D:\cbb\研一课程作业\研一下\大数据技术与应用\20260310\A股大数据分析与预测平台_期末汇报_中期模板增强版.pptx'
$shortTitles=@('A股大数据分析与预测平台','目录','项目升级','项目价值','数据资产','技术路线','数据来源','数据治理','预处理','市场洞察','风险监测','模型设计','模型评估','模型结果','平台展示','总结展望','谢谢聆听')
$app=New-Object -ComObject PowerPoint.Application
$app.Visible=-1
try{
  $p=$app.Presentations.Open($ppt,$false,$false,$false)
  for($s=1;$s -le $p.Slides.Count;$s++){
    $slide=$p.Slides.Item($s); $textShapes=@()
    for($i=1;$i -le $slide.Shapes.Count;$i++){ $sh=$slide.Shapes.Item($i); if($sh.HasTextFrame -and $sh.TextFrame.HasText){$textShapes+=$sh} }
    if($s -eq 1){
      $main=$textShapes | Sort-Object {$_.Top} | Select-Object -First 1
      $main.TextFrame.TextRange.Text=$shortTitles[$s-1]; $main.TextFrame.TextRange.Font.Size=34
    } else {
      $title=$textShapes | Where-Object {$_.Top -lt 110} | Sort-Object {$_.Left} | Select-Object -First 1
      if($title){$title.TextFrame.TextRange.Text=$shortTitles[$s-1]; $title.TextFrame.TextRange.Font.Size=32}
    }
    foreach($sh in $textShapes){
      $txt=$sh.TextFrame.TextRange.Text
      if($txt.Length -gt 52){$sh.TextFrame.TextRange.Font.Size=15}
      elseif($txt.Length -gt 30 -and $sh.Top -gt 110){$sh.TextFrame.TextRange.Font.Size=17}
      if($sh.Top -gt 110 -and $sh.Height -lt 55 -and $txt.Length -gt 12){$sh.TextFrame.TextRange.Font.Size=16}
    }
  }
  # Make model-method page compact and readable in its two inherited panels.
  $m=$p.Slides.Item(12); $ts=@(); for($i=1;$i -le $m.Shapes.Count;$i++){if($m.Shapes.Item($i).HasTextFrame -and $m.Shapes.Item($i).TextFrame.HasText){$ts+=$m.Shapes.Item($i)}}
  if($ts.Count -ge 8){$ts[1].TextFrame.TextRange.Text='方法A：朴素基线';$ts[2].TextFrame.TextRange.Text='昨日收盘价作为下一日预测，是所有复杂模型必须超越的强基线。';$ts[3].TextFrame.TextRange.Text='方法B：线性回归';$ts[4].TextFrame.TextRange.Text='使用价格、均线、成交量等特征，作为可解释的基准模型。';$ts[5].TextFrame.TextRange.Text='方法C：随机森林';$ts[6].TextFrame.TextRange.Text='与线性回归使用相同特征，检验非线性集成是否增益。';$ts[7].TextFrame.TextRange.Text='方法D：ARIMA滚动预测';}
  $p.Save();$p.Close()
}finally{$app.Quit()}
Write-Output 'polished'
