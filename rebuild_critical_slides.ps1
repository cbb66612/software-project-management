$ErrorActionPreference='Stop'
$ppt='D:\cbb\研一课程作业\研一下\大数据技术与应用\20260310\A股大数据分析与预测平台_期末汇报_中期模板增强版.pptx'
$root='D:\cbb\研一课程作业\研一下\大数据技术与应用\20260310'
function Add-Text($slide,$text,$x,$y,$w,$h,$size,$color,$bold=$false){$s=$slide.Shapes.AddTextbox(1,$x,$y,$w,$h);$s.TextFrame.TextRange.Text=$text;$s.TextFrame.TextRange.Font.NameFarEast='思源宋体';$s.TextFrame.TextRange.Font.Size=$size;$s.TextFrame.TextRange.Font.Color.RGB=$color;$s.TextFrame.TextRange.Font.Bold=if($bold){-1}else{0};$s.TextFrame.WordWrap=-1;return $s}
function Add-Box($slide,$x,$y,$w,$h,$line,$fill){$s=$slide.Shapes.AddShape(1,$x,$y,$w,$h);$s.Line.ForeColor.RGB=$line;$s.Line.Weight=1.5;$s.Fill.ForeColor.RGB=$fill;return $s}
$red=128;$dark=3748655;$grey=7763839;$white=16777215;$light=16316664
$app=New-Object -ComObject PowerPoint.Application;$app.Visible=-1
try{
 $p=$app.Presentations.Open($ppt,$false,$false,$false)
 # Slide 10: rebuild market-insight area with the two real output figures.
 $s=$p.Slides.Item(10);$cover=$s.Shapes.AddShape(1,0,0,1280,720);$cover.Fill.ForeColor.RGB=$white;$cover.Line.Visible=0
 $r=$s.Shapes.AddShape(1,40,48,4,40);$r.Fill.ForeColor.RGB=$red;$r.Line.Visible=0
 Add-Text $s '市场洞察' 56 47 500 55 32 $dark $true|Out-Null
 Add-Text $s '从全市场样本中同时观察规模增长、年度收益与风险波动' 57 100 900 28 16 $grey|Out-Null
 Add-Box $s 40 145 580 330 $red $white|Out-Null;Add-Box $s 655 145 580 330 $grey $white|Out-Null
 $s.Shapes.AddPicture("$root\outputs\stage3_market_insights\01_market_scale.png",$false,$true,58,190,545,220)|Out-Null
 $s.Shapes.AddPicture("$root\outputs\stage3_market_insights\02_return_volatility.png",$false,$true,673,190,545,220)|Out-Null
 Add-Text $s '市场规模持续扩大' 60 155 430 28 20 $red $true|Out-Null;Add-Text $s '收益率与波动率联读' 675 155 430 28 20 $grey $true|Out-Null
 Add-Box $s 40 505 1195 135 $red $white|Out-Null
 Add-Text $s '关键发现：2015—2025年股票数量由2,878增长至5,467；2020—2021年波动明显抬升。市场分析不能只看“涨没涨”，还要同时判断“稳不稳”。' 65 530 1130 70 20 $dark $false|Out-Null
 # Slide 13: rebuild experimental evaluation area with the latest fair backtest result.
 $s=$p.Slides.Item(13);$cover=$s.Shapes.AddShape(1,0,0,1280,720);$cover.Fill.ForeColor.RGB=$white;$cover.Line.Visible=0
 $r=$s.Shapes.AddShape(1,40,48,4,40);$r.Fill.ForeColor.RGB=$red;$r.Line.Visible=0
 Add-Text $s '模型评估' 56 47 500 55 32 $dark $true|Out-Null
 Add-Text $s '按时间顺序切分：训练2,141条，测试536条；ARIMA采用walk-forward滚动预测。' 57 105 1080 28 16 $grey|Out-Null
 Add-Box $s 40 155 510 365 $red $white|Out-Null;Add-Box $s 580 155 655 365 $grey $white|Out-Null
 Add-Text $s '回测设置与评价指标' 70 182 400 30 22 $red $true|Out-Null
 Add-Text $s ("• 朴素基线：昨日收盘价`r`n• 线性回归、随机森林：同一特征集`r`n• ARIMA：滚动一步预测`r`n• 指标：MAE、RMSE、R²、MAPE、方向准确率") 75 235 430 200 19 $dark $false|Out-Null
 Add-Text $s '四模型回测结果' 610 182 400 30 22 $grey $true|Out-Null
 Add-Text $s '模型              MAE      RMSE      R²       MAPE     方向' 615 235 570 28 16 $dark $true|Out-Null
 Add-Text $s '朴素基线          0.1123   0.1599    0.9944   1.08%    —' 615 275 570 25 15 $dark $false|Out-Null
 Add-Text $s '线性回归          0.1139   0.1612    0.9943   1.09%    47.39%' 615 310 570 25 15 $dark $false|Out-Null
 Add-Text $s '随机森林          0.1436   0.1995    0.9912   1.39%    47.01%' 615 345 570 25 15 $dark $false|Out-Null
 Add-Text $s 'ARIMA滚动预测     0.1613   0.2310    0.9882   1.53%    49.81%' 615 380 570 25 15 $dark $false|Out-Null
 Add-Box $s 40 550 1195 95 $red $white|Out-Null
 Add-Text $s '结论：朴素基线当前最优，复杂模型尚未稳定超越“昨日收盘价”。这说明短期价格惯性很强，也体现了本实验的公平性与可信度。' 65 572 1130 48 20 $red $true|Out-Null
 $p.Save();$p.Close()
}finally{$app.Quit()}
Write-Output 'rebuilt critical slides'
