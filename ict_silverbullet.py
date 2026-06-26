# # // This Pine Script™ code is subject to the terms of the Mozilla Public License 2.0 at https://mozilla.org/MPL/2.0/
# # // © fluxchart

# # //@version=5

# # const bool DEBUG = false
# # const int showLastXLiqs = 10
# # const int maxDistanceToLastBar = 50000 // Affects Running Time
# # const int atrLen = 5
# # const bool maxTPLastHour = false
# # const int extendFVG = 15

# # var initRun = true

# # indicator("ICT Silver Bullet | Flux Charts", shorttitle = "Silver Bullet | Flux Charts", overlay = true, max_boxes_count = 500, max_labels_count = 500, max_lines_count = 500)

# # nySession1 = "1000-1100"
# # nySession2 = "1400-1500"
# # londonSession = "0300-0400"

# # //pivotLenLiq = input.int(4, "Pivot Length", group = "General Configuration", display = display.none)
# # executionType = input.string("FVG", "Execution Type", options = ["FVG", "MSS"], group = "General Configuration", tooltip = "FVG -> recommended for 1-min timeframe.\n\nMSS -> recommended for 5-min timeframe.")
# # mssOffset = input.int(10, "MSS Swing Length", group = "General Configuration")
# # breakoutMethod = input.string("Wick", "Breakout Method", options = ["Close", "Wick"], group = "General Configuration")
# # fvgBars = input.string("Same Type", "FVG Detection", options = ["Same Type", "All"], tooltip = "Same Type -> All 3 bars that formed the FVG should be the same type. (Bullish / Bearish) \n\nAll -> Bar types may vary between bullish / bearish.", group = "General Configuration")
# # fvgSensEnabled = input.bool(true, "", "", "sens", "General Configuration")
# # fvgSensitivityText = input.string("Extreme", "FVG Detection Sensitivity", options = ["Extreme", "High", "Normal", "Low"], inline = "sens", group = "General Configuration")
# # fvgEntry = DEBUG ? input.string("Along", "FVG Entry", options = ["All", "Along", "Inverse"], group = "General Configuration") : "Along"
# # allowGaps = true
# # fvgSensitivity = fvgSensitivityText == "Extreme" ? 6 : fvgSensitivityText == "High" ? 2 : fvgSensitivityText == "Normal" ? 1.5 : 1
# # showSessions = input.bool(true, "Show Sessions", inline = "2", group = "General Configuration")
# # showHL = input.bool(false, "Highs / Lows", inline = "2", group = "General Configuration")
# # showFVGs = input.bool(true, "FVGs", inline = "2", group = "General Configuration")
# # showTPSL = input.bool(true, "TP / SL", inline = "2", group = "General Configuration")

# # tpslMethod = input.string("Dynamic", "TP / SL Method", options = ["Dynamic", "Fixed"], group = "TP / SL")
# # riskAmount = input.string("Normal", "Risk", options = ["High", "Normal", "Low"], group = "TP / SL", tooltip = "The risk amount when Dynamic TP / SL method is selected.")
# # tpPercent = input.float(0.3, "Take Profit %", group = "TP / SL")
# # slPercent = input.float(0.4, "Stop Loss %", group = "TP / SL")
# # closePositionAtEndSession = input.bool(true, "Close Position @ Session End", group = "TP / SL")

# # RR = DEBUG ? input.float(0.99, "Risk:Reward Ratio", group = "Debug") : 0.99
# # //requireFVGRetracement = DEBUG ? input.bool(true, "Require FVG Retracement", group = "Debug") : true
# # requireFVGRetracement = DEBUG ? input.bool(true, "[DBG] Require FVG Retracement", group = "Debug") : true

# # //slATRMult = DEBUG ? input.float(6, "SL ATR Mult", group = "Debug") : 6
# # slATRMult = riskAmount == "High" ? 6.5 : riskAmount == "Normal" ? 5.5 : 3.5

# # executeInsideSession = DEBUG ? input.bool(true, "Must Execute Inside Session", group = "Debug", display = display.none) : true
# # ny1Enabled = DEBUG ? input.bool(true, "NY 1", group = "Debug", display = display.none) : true
# # ny2Enabled = DEBUG ? input.bool(true, "NY 2", group = "Debug", display = display.none) : true
# # lnEnabled = DEBUG ? input.bool(true, "London", group = "Debug", display = display.none) : true

# # backtestDisplayEnabled = input.bool(true, "Enabled", group = "Backtesting Dashboard", display = display.none)
# # backtestingLocation = input.string("Top Center", "Position", options = ["Top Right", "Right Center", "Top Center"], group = "Backtesting Dashboard", display = display.none)
# # fillBackgrounds = input.bool(true, "Fill Backgrounds", group = "Backtesting Dashboard", display = display.none)
# # screenerColor = input.color(#1B1F2B, 'Background', inline = "1", group = 'Backtesting Dashboard', display = display.none)

# # highColor = input.color(color.green, "Buy", inline = "colors", group = "Visuals")
# # lowColor = input.color(color.red, "Sell", inline = "colors", group = "Visuals")
# # textColor = input.color(color.white, "Text", inline = "colors", group = "Visuals")

# # buyAlertEnabled = input.bool(true, "Buy Signal", inline = "BS", group = "Alerts")
# # sellAlertEnabled = input.bool(true, "Sell Signal", inline = "BS", group = "Alerts")
# # tpAlertEnabled = input.bool(true, "Take-Profit Signal", inline = "TS", group = "Alerts")
# # slAlertEnabled = input.bool(true, "Stop-Loss Signal ", inline = "TS", group = "Alerts")

# # buyAlertTick = false
# # sellAlertTick = false
# # tpAlertTick = false
# # slAlertTick = false

# # type FVG
# #     int startTime
# #     int endTime
# #     float top
# #     float bottom
# #     bool isBull

# # type Sweep
# #     int startTime
# #     int endTime
# #     string side
# #     float price

# # type SilverBullet
# #     string state
# #     int startTime

# #     int lastHour = na
# #     float lastHourHigh = na
# #     float lastHourLow = na
# #     Sweep brokenSweep = na
# #     float slTarget
# #     float tpTarget
# #     string entryType
# #     int entryTime
# #     int exitTime
# #     float entryPrice
# #     float exitPrice
# #     int dayEndedBeforeExit
# #     FVG fvg


# # var lineX = array.new<line>()
# # var boxX = array.new<box>()
# # var labelX = array.new<label>()

# # var SilverBullet[] sbList = array.new<SilverBullet>(0)
# # var SilverBullet lastSB = na

# # atr = ta.atr(atrLen)

# # diffPercent (float val1, float val2) =>
# #     (math.abs(val1 - val2) / val2) * 100.0

# # getPosition (positionText) =>
# #     if positionText == "Top Right"
# #         position.top_right
# #     else if positionText == "Top Center"
# #         position.top_center
# #     else if positionText == "Right Center"
# #         position.middle_right
# #     else if positionText == "Left Center"
# #         position.middle_left
# #     else if positionText == "Bottom Center"
# #         position.bottom_center
# #     else if positionText == "Middle Center"
# #         position.middle_center

# # tfInMin = timeframe.in_seconds() / 60
# # if tfInMin > 5
# #     runtime.error("Silver Bullet indicator only works timeframes <= 5 Minutes.")

# # //#region Liqs
# # int barLength = 60 / tfInMin
# # float high12 = ta.highest(barLength)
# # float low12 = ta.lowest(barLength)
# # float highMSS = ta.highest(mssOffset)
# # float lowMSS = ta.lowest(mssOffset)
# # int lastHourTime = time[barLength]
# # //#endregion

# # sessionBegins(sess) =>
# #     t = time("1440", sess, "America/New_York")
# #     is_first = na(t[1]) and not na(t) or t[1] < t

# # newSession = (ny1Enabled and sessionBegins(nySession1)) or (ny2Enabled and sessionBegins(nySession2)) or (lnEnabled and sessionBegins(londonSession))
# # insideSession = (ny1Enabled and not na(time("", nySession1, "America/New_York"))) or (ny2Enabled and not na (time("", nySession2, "America/New_York"))) or (lnEnabled and not na(time("", londonSession, "America/New_York")))
# # endSession = (not insideSession and insideSession[1])

# # //#region Silver Bullet
# # if bar_index > last_bar_index - maxDistanceToLastBar
# #     // FVG End
# #     if not na(lastSB) and endSession
# #         if not na(lastSB.fvg)
# #             if na(lastSB.fvg.endTime)
# #                 lastSB.fvg.endTime := time
    
# #     if not na(lastSB)
# #         if not na(lastSB.fvg)
# #             if na(lastSB.fvg.endTime) and ((lastSB.fvg.isBull and low <= lastSB.fvg.bottom) or (not lastSB.fvg.isBull and high >= lastSB.fvg.top))
# #                 lastSB.fvg.endTime := time
# #     if true
# #         // Find Session Start
# #         if newSession
# #             createNewSB = true
# #             if not na(lastSB)
# #                 if not na(lastSB.entryPrice) and na(lastSB.exitPrice)
# #                     if closePositionAtEndSession
# #                         lastSB.dayEndedBeforeExit := time[1]
# #                         lastSB.exitTime := time
# #                         lastSB.exitPrice := close
# #                     else
# #                         createNewSB := false // Don't enter if a trade is already entered
                    
# #             if createNewSB
# #                 newSB = SilverBullet.new("Waiting For Liquidity Break", time)
# #                 newSB.lastHourHigh := high12
# #                 newSB.lastHourLow := low12
# #                 newSB.lastHour := lastHourTime
# #                 sbList.unshift(newSB)
# #                 lastSB := newSB

# #         if not na(lastSB)
# #             // FVG
# #             fvgEnter = false
# #             if na(lastSB.fvg) and lastSB.state != "Waiting For Liquidity Break" and ((not executeInsideSession) or insideSession)
# #                 bearCondition = false
# #                 bullCondition = false

# #                 firstBarSize = math.max(open, close) - math.min(open, close)
# #                 secondBarSize = math.max(open[1], close[1]) - math.min(open[1], close[1])
# #                 thirdBarSize = math.max(open[2], close[2]) - math.min(open[2], close[2])
# #                 barSizeSum = firstBarSize + secondBarSize + thirdBarSize

# #                 barSizeCheck = true
# #                 //if (secondBarSize * fvgSensitivity < (firstBarSize + thirdBarSize) * 1.5)
# #                     //barSizeCheck := false

# #                 fvgBarsCheck = false
# #                 if fvgBars == "Same Type"
# #                     if (open > close and open[1] > close[1] and open[2] > close[2]) or (open <= close and open[1] <= close[1] and open[2] <= close[2])
# #                         fvgBarsCheck := true
# #                 else
# #                     fvgBarsCheck := true

# #                 if fvgBarsCheck and barSizeCheck
# #                     maxCODiff = math.max(math.abs(close[2] - open[1]), math.abs(close[1] - open))
# #                     bearCondition := ((not fvgSensEnabled) or (barSizeSum * fvgSensitivity > atr / 1.5)) and (allowGaps or (maxCODiff <= atr))
# #                     bullCondition := ((not fvgSensEnabled) or (barSizeSum * fvgSensitivity > atr / 1.5)) and (allowGaps or (maxCODiff <= atr))

# #                 bearFVG = high < low[2] and close[1] < low[2] and bearCondition
# #                 bullFVG = low > high[2] and close[1] > high[2] and bullCondition

# #                 FVGSize = bearFVG ? math.abs(low[2] - high) : bullFVG ? math.abs(low - high[2]) : 0
# #                 FVGSizeEnough = (FVGSize * fvgSensitivity > atr)
            
# #                 if (bearFVG or bullFVG) and (FVGSizeEnough or (not fvgSensEnabled))
# #                     if (fvgEntry == "All")
# #                         fvgEnter := true
                    
# #                     if (fvgEntry == "Along")
# #                         if (lastSB.entryType == "Long" and bullFVG) or (lastSB.entryType == "Short" and bearFVG)
# #                             fvgEnter := true
                    
# #                     if (fvgEntry == "Inverse")
# #                         if (lastSB.entryType == "Long" and bearFVG) or (lastSB.entryType == "Short" and bullFVG)
# #                             fvgEnter := true
# #                     lastSB.fvg := FVG.new(time, na, bearFVG ? low[2] : low, bearFVG ? high : high[2], bullFVG)

# #             // Find Liquidity Breaks
# #             if lastSB.state == "Waiting For Liquidity Break"
# #                 if time > lastSB.startTime
# #                     if (breakoutMethod == "Close" ? close : low) < lastSB.lastHourLow
# #                         lastSB.brokenSweep := Sweep.new(lastSB.lastHour, time, "Sellside", lastSB.lastHourLow)
# #                         lastSB.entryType := "Long"
# #                         lastSB.state := "Waiting For Execution"
                    
# #                     else if (breakoutMethod == "Close" ? close : high) > lastSB.lastHourHigh
# #                         lastSB.brokenSweep := Sweep.new(lastSB.lastHour, time, "Buyside", lastSB.lastHourHigh)
# #                         lastSB.entryType := "Short"
# #                         lastSB.state := "Waiting For Execution"
# #             // Execute
# #             if lastSB.state == "Waiting For Execution" and ((not executeInsideSession) or insideSession)
# #                 if time > lastSB.brokenSweep.endTime
# #                     if executionType == "MSS"
# #                         if lastSB.brokenSweep.side == "Buyside" // Short
# #                             if (breakoutMethod == "Close" ? close : low) < lowMSS[1]
# #                                 sellAlertTick := true
# #                                 lastSB.state := "Entry Taken"
# #                                 lastSB.entryTime := time
# #                                 lastSB.entryPrice := (breakoutMethod == "Close" ? close : lowMSS[1])
# #                                 if tpslMethod == "Fixed"
# #                                     lastSB.slTarget := lastSB.entryPrice * (1 + slPercent / 100.0)
# #                                     lastSB.tpTarget := lastSB.entryPrice * (1 - tpPercent / 100.0)
# #                                 else
# #                                     lastSB.slTarget := highMSS + atr * slATRMult
# #                                     lastSB.tpTarget := lastSB.entryPrice - (math.abs(lastSB.entryPrice - lastSB.slTarget) * RR)
# #                         else // Long
# #                             if (breakoutMethod == "Close" ? close : high) > highMSS[1]
# #                                 buyAlertTick := true
# #                                 lastSB.state := "Entry Taken"
# #                                 lastSB.entryTime := time
# #                                 lastSB.entryPrice := (breakoutMethod == "Close" ? close : highMSS[1])
# #                                 if tpslMethod == "Fixed"
# #                                     lastSB.slTarget := lastSB.entryPrice * (1 - slPercent / 100.0)
# #                                     lastSB.tpTarget := lastSB.entryPrice * (1 + tpPercent / 100.0)
# #                                 else
# #                                     lastSB.slTarget := lowMSS - atr * slATRMult
# #                                     lastSB.tpTarget := lastSB.entryPrice + (math.abs(lastSB.entryPrice - lastSB.slTarget) * RR)
# #                     else if fvgEnter and executionType == "FVG"
# #                         if not requireFVGRetracement
# #                             lastSB.state := "Entry Taken"
# #                             lastSB.entryTime := time
# #                             lastSB.entryPrice := close
# #                             if lastSB.entryType == "Long"
# #                                 buyAlertTick := true
# #                                 if tpslMethod == "Fixed"
# #                                     lastSB.slTarget := lastSB.entryPrice * (1 - slPercent / 100.0)
# #                                     lastSB.tpTarget := lastSB.entryPrice * (1 + tpPercent / 100.0)
# #                                 else
# #                                     lastSB.slTarget := lowMSS - atr * slATRMult
# #                                     lastSB.tpTarget := lastSB.entryPrice + (math.abs(lastSB.entryPrice - lastSB.slTarget) * RR)
# #                             else
# #                                 sellAlertTick := true
# #                                 if tpslMethod == "Fixed"
# #                                     lastSB.slTarget := lastSB.entryPrice * (1 + slPercent / 100.0)
# #                                     lastSB.tpTarget := lastSB.entryPrice * (1 - tpPercent / 100.0)
# #                                 else
# #                                     lastSB.slTarget := highMSS + atr * slATRMult
# #                                     lastSB.tpTarget := lastSB.entryPrice - (math.abs(lastSB.entryPrice - lastSB.slTarget) * RR)
# #                         else
# #                             lastSB.state := "FVG Retracement"

# #     // FVG Retracement
# #     if not na(lastSB)
# #         if lastSB.state == "FVG Retracement" and ((not executeInsideSession) or insideSession)
# #             if (lastSB.fvg.isBull and (breakoutMethod == "Close" ? close : low) < lastSB.fvg.top) or (not lastSB.fvg.isBull and (breakoutMethod == "Close" ? close : high) > lastSB.fvg.bottom)
# #                 lastSB.state := "Entry Taken"
# #                 lastSB.entryTime := time
# #                 lastSB.entryPrice := close
# #                 if lastSB.entryType == "Long"
# #                     buyAlertTick := true
# #                     if tpslMethod == "Fixed"
# #                         lastSB.slTarget := lastSB.entryPrice * (1 - slPercent / 100.0)
# #                         lastSB.tpTarget := lastSB.entryPrice * (1 + tpPercent / 100.0)
# #                     else
# #                         lastSB.slTarget := lowMSS - atr * slATRMult
# #                         lastSB.tpTarget := lastSB.entryPrice + (math.abs(lastSB.entryPrice - lastSB.slTarget) * RR)
# #                 else
# #                     sellAlertTick := true
# #                     if tpslMethod == "Fixed"
# #                         lastSB.slTarget := lastSB.entryPrice * (1 + slPercent / 100.0)
# #                         lastSB.tpTarget := lastSB.entryPrice * (1 - tpPercent / 100.0)
# #                     else
# #                         lastSB.slTarget := highMSS + atr * slATRMult
# #                         lastSB.tpTarget := lastSB.entryPrice - (math.abs(lastSB.entryPrice - lastSB.slTarget) * RR)
    
# #     // Entry Taken
# #     if not na(lastSB)
# #         if lastSB.state == "Entry Taken"
# #             if tpslMethod == "Fixed"
# #                 // Take Profit
# #                 if lastSB.entryType == "Long" and ((high / lastSB.entryPrice) - 1) * 100 >= tpPercent
# #                     tpAlertTick := true
# #                     lastSB.exitPrice := lastSB.entryPrice * (1 + tpPercent / 100.0)
# #                     lastSB.exitTime := time
# #                     lastSB.state := "Take Profit"
# #                 if lastSB.entryType == "Short" and ((low / lastSB.entryPrice) - 1) * 100 <= -tpPercent
# #                     tpAlertTick := true
# #                     lastSB.exitPrice := lastSB.entryPrice * (1 - tpPercent / 100.0)
# #                     lastSB.exitTime := time
# #                     lastSB.state := "Take Profit"
                
# #                 // Stop Loss
# #                 if lastSB.entryType == "Long" and ((low / lastSB.entryPrice) - 1) * 100 <= -slPercent
# #                     slAlertTick := true
# #                     lastSB.exitPrice := lastSB.entryPrice * (1 - slPercent / 100.0)
# #                     lastSB.exitTime := time
# #                     lastSB.state := "Stop Loss"
# #                 if lastSB.entryType == "Short" and ((high / lastSB.entryPrice) - 1) * 100 >= slPercent
# #                     slAlertTick := true
# #                     lastSB.exitPrice := lastSB.entryPrice * (1 + slPercent / 100.0)
# #                     lastSB.exitTime := time
# #                     lastSB.state := "Stop Loss"
# #             else
# #                 // Take Profit
# #                 if lastSB.entryType == "Long" and ((maxTPLastHour and high >= lastSB.lastHourHigh) or high >= lastSB.tpTarget)
# #                     tpAlertTick := true
# #                     lastSB.exitPrice := (high >= math.max(lastSB.lastHourHigh, lastSB.tpTarget) ? math.max(lastSB.lastHourHigh, lastSB.tpTarget) : math.min(lastSB.lastHourHigh, lastSB.tpTarget))
# #                     lastSB.exitTime := time
# #                     lastSB.state := "Take Profit"
# #                 if lastSB.entryType == "Short" and ((maxTPLastHour and low <= lastSB.lastHourLow) or low <= lastSB.tpTarget)
# #                     tpAlertTick := true
# #                     lastSB.exitPrice := (low <= math.min(lastSB.lastHourLow, lastSB.tpTarget) ? math.min(lastSB.lastHourLow, lastSB.tpTarget) : math.max(lastSB.lastHourLow, lastSB.tpTarget))
# #                     lastSB.exitTime := time
# #                     lastSB.state := "Take Profit"
                
# #                 // Stop Loss
# #                 if lastSB.entryType == "Long" and low <= lastSB.slTarget
# #                     slAlertTick := true
# #                     lastSB.exitPrice := lastSB.slTarget
# #                     lastSB.exitTime := time
# #                     lastSB.state := "Stop Loss"
# #                 if lastSB.entryType == "Short" and high >= lastSB.slTarget
# #                     slAlertTick := true
# #                     lastSB.exitPrice := lastSB.slTarget
# #                     lastSB.exitTime := time
# #                     lastSB.state := "Stop Loss"
# # //#endregion

# # //#region Plotting
# # tfs = (30 / (timeframe.in_seconds(timeframe.period) / 60))

# # plotColor = color.new(textColor, 60)
# # plotchar(not na(time("", nySession1, "America/New_York")) and newSession and showSessions, title = 'NY Session 1', location = location.top, text='10-11 AM\nNY', color=color.new(color.black, 100), textcolor=plotColor, offset= +tfs)
# # plotchar(not na(time("", nySession2, "America/New_York")) and newSession and showSessions, title = 'NY Session 2', location = location.top, text='2-3 PM\nNY', color=color.new(color.black, 100), textcolor=plotColor, offset= +tfs)
# # plotchar(not na(time("", londonSession, "America/New_York")) and newSession and showSessions, title = 'London Session', location = location.top, text='3-4 AM\nNY', color=color.new(color.black, 100), textcolor=plotColor, offset= +tfs)

# # if (newSession or endSession) and showSessions
# #     line.new(bar_index, close, bar_index, close + syminfo.mintick, color = plotColor, extend=extend.both)

# # //#endregion

# # //#region Render Silver Bullets

# # renderTopSL = false
# # renderBottomSL = false
# # renderTopTP = false
# # renderBottomTP = false

# # if not na(lastSB)
# #     if lastSB.state == "Stop Loss" and time > lastSB.exitTime
# #         if lastSB.entryType == "Long"
# #             renderBottomSL := true
# #         else
# #             renderTopSL := true
# #         lastSB.state := "Done"
# #     if lastSB.state == "Take Profit"
# #         if lastSB.entryType == "Long"
# #             renderTopTP := true
# #         else
# #             renderBottomTP := true
# #         lastSB.state := "Done"

# # plotshape(renderTopSL, "", shape.circle, location.abovebar, color.red, textcolor = textColor, text = "SL", size = size.tiny)
# # plotshape(renderBottomSL, "", shape.circle, location.belowbar, color.red, textcolor = textColor, text = "SL", size = size.tiny)
# # plotshape(renderTopTP, "", shape.xcross, location.abovebar, color.blue, textcolor = textColor, text = "TP", size = size.tiny)
# # plotshape(renderBottomTP, "", shape.xcross, location.belowbar, color.blue, textcolor = textColor, text = "TP", size = size.tiny)

# # //#endregion

# # //#region Alerts
# # if barstate.islastconfirmedhistory
# #     initRun := false

# # alertcondition(buyAlertTick and not initRun, "Buy Signal", "")
# # alertcondition(sellAlertTick and not initRun, "Sell Signal", "")
# # alertcondition(tpAlertTick and not initRun, "Take-Profit Signal", "")
# # alertcondition(slAlertTick and not initRun, "Stop-Loss Signal", "")

# # if not initRun
# #     if buyAlertTick and buyAlertEnabled
# #         alert("Buy Signal")
# #     if sellAlertTick and sellAlertEnabled
# #         alert("Sell Signal")
    
# #     if tpAlertTick and tpAlertEnabled
# #         alert("Take-Profit Signal")
# #     if slAlertTick and slAlertEnabled
# #         alert("Stop-Loss Signal")

# # //#endregion

# # if barstate.isconfirmed
# #     if lineX.size() > 0
# #         for i = 0 to lineX.size() - 1
# #             line.delete(lineX.get(i))

# #     if boxX.size() > 0
# #         for i = 0 to boxX.size() - 1
# #             box.delete(boxX.get(i))
    
# #     if labelX.size() > 0
# #         for i = 0 to labelX.size() - 1
# #             label.delete(labelX.get(i))

# #     lineX.clear()
# #     boxX.clear()
# #     labelX.clear()
    
# #     if sbList.size() > 0
# #         for i = 0 to sbList.size() - 1
# #             curSB = sbList.get(i)

# #             // Last Hour
# #             if not na(curSB.brokenSweep) and showHL
# #                 lineX.push(line.new(curSB.brokenSweep.startTime, curSB.lastHourHigh, curSB.brokenSweep.endTime, curSB.lastHourHigh, xloc = xloc.bar_time, color = lowColor, style = (curSB.brokenSweep.price == curSB.lastHourHigh ? line.style_dashed : line.style_solid)))
# #                 lineX.push(line.new(curSB.brokenSweep.startTime, curSB.lastHourLow, curSB.brokenSweep.endTime, curSB.lastHourLow, xloc = xloc.bar_time, color =highColor, style = (curSB.brokenSweep.price == curSB.lastHourLow ? line.style_dashed : line.style_solid)))

# #             if not na(curSB.entryTime)
# #                 // Entry Label
# #                 if curSB.entryType == "Long"
# #                     labelX.push(label.new(curSB.entryTime, close, "Buy", xloc = xloc.bar_time, yloc = yloc.belowbar, textcolor = textColor, color = highColor, style = label.style_label_up, size = size.small))
# #                 else
# #                     labelX.push(label.new(curSB.entryTime, close, "Sell", xloc = xloc.bar_time, yloc = yloc.abovebar, textcolor = textColor, color = lowColor, style = label.style_label_down, size = size.small))
            
# #                 // FVG
# #                 if showFVGs
# #                     if not na(curSB.fvg)
# #                         boxX.push(box.new(curSB.fvg.startTime, curSB.fvg.top, nz(curSB.fvg.endTime, time("", -extendFVG)), curSB.fvg.bottom, border_width = 0, xloc = xloc.bar_time, bgcolor = (curSB.fvg.isBull ? highColor : lowColor)))

# #             // TP / SL
# #             if not na(curSB.entryTime)
# #                 if showTPSL
# #                     offset = atr / 3.0
# #                     boxX.push(box.new(curSB.entryTime, curSB.tpTarget + offset, nz(curSB.exitTime, time("", -extendFVG)), curSB.tpTarget - offset, text = "TAKE PROFIT (" + str.tostring(curSB.tpTarget, format.mintick) + ")", text_color = textColor, xloc = xloc.bar_time, border_width = 0, bgcolor = color.new(highColor, 50), text_size = size.small))
# #                     boxX.push(box.new(curSB.entryTime, curSB.slTarget + offset, nz(curSB.exitTime, time("", -extendFVG)), curSB.slTarget - offset, text = "STOP LOSS (" + str.tostring(curSB.slTarget, format.mintick) + ")", text_color = textColor, xloc = xloc.bar_time, border_width = 0, bgcolor = color.new(lowColor, 50) , text_size = size.small))

# #             if not na(curSB.dayEndedBeforeExit)
# #                 labelX.push(label.new(curSB.dayEndedBeforeExit, close, "Exit", xloc = xloc.bar_time, yloc = yloc.belowbar, textcolor = textColor, color = color.yellow, style = label.style_circle, size = size.tiny))

# # //#region Backtesting Dashboard

# # if barstate.islast and backtestDisplayEnabled
# #     var table backtestDisplay = table.new(getPosition(backtestingLocation), 2, 10, bgcolor = screenerColor, frame_width = 2, frame_color = color.black, border_width = 1, border_color = color.black)
    
# #     float totalSBProfitPercent = 0
# #     int successfulTrades = 0
# #     int unsuccessfulTrades = 0

# #     if sbList.size() > 0
# #         for i = 0 to sbList.size() - 1
# #             curSB = sbList.get(i)
# #             if not na(curSB.entryPrice)
# #                 isSuccess = false
# #                 if not na(curSB.exitPrice)
# #                     if (curSB.entryType == "Long" and curSB.exitPrice > curSB.entryPrice) or (curSB.entryType == "Short" and curSB.exitPrice < curSB.entryPrice)
# #                         totalSBProfitPercent += math.abs(diffPercent(curSB.entryPrice, curSB.exitPrice))
# #                         isSuccess := true
# #                     else
# #                         totalSBProfitPercent -= math.abs(diffPercent(curSB.entryPrice, curSB.exitPrice))
# #                         isSuccess := false

# #                 if isSuccess
# #                     successfulTrades += 1
# #                 else
# #                     unsuccessfulTrades += 1
    
# #     // Header
# #     table.merge_cells(backtestDisplay, 0, 0, 1, 0)
# #     table.cell(backtestDisplay, 0, 0, "SB Backtesting", text_color = color.white, bgcolor = screenerColor)

# #     // Total ORBs
# #     table.cell(backtestDisplay, 0, 1, "Total Entries", text_color = color.white, bgcolor = screenerColor)
# #     table.cell(backtestDisplay, 1, 1, str.tostring(successfulTrades + unsuccessfulTrades), text_color = color.white, bgcolor = screenerColor)

# #     // Wins
# #     table.cell(backtestDisplay, 0, 2, "Wins", text_color = color.white, bgcolor = screenerColor)
# #     table.cell(backtestDisplay, 1, 2, str.tostring(successfulTrades), text_color = color.white, bgcolor = screenerColor)

# #     // Losses
# #     table.cell(backtestDisplay, 0, 3, "Losses", text_color = color.white, bgcolor = screenerColor)
# #     table.cell(backtestDisplay, 1, 3, str.tostring(unsuccessfulTrades), text_color = color.white, bgcolor = screenerColor)

# #     // Winrate
# #     table.cell(backtestDisplay, 0, 4, "Winrate", text_color = color.white, bgcolor = screenerColor)
# #     table.cell(backtestDisplay, 1, 4, str.tostring(100.0 * (successfulTrades / (successfulTrades + unsuccessfulTrades)), "#.##") + "%", text_color = color.white, bgcolor = screenerColor)

# #     // Average Profit %
# #     table.cell(backtestDisplay, 0, 5, "Average Profit", text_color = color.white, bgcolor = screenerColor)
# #     table.cell(backtestDisplay, 1, 5, str.tostring(totalSBProfitPercent / (successfulTrades + unsuccessfulTrades), "#.##") + "%", text_color = color.white, bgcolor = screenerColor)

# #     // Total Profit %
# #     table.cell(backtestDisplay, 0, 6, "Total Profit", text_color = color.white, bgcolor = screenerColor)
# #     table.cell(backtestDisplay, 1, 6, str.tostring(totalSBProfitPercent, "#.##") + "%", text_color = color.white, bgcolor = screenerColor)

# # //#endregion
# #33333333333333333333333333333333333333333333333333333333333

# // This work is licensed under a Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0) https://creativecommons.org/licenses/by-nc-sa/4.0/
# // ©LuxAlgo

# //@version=5
# indicator("ICT Silver Bullet [LuxAlgo]", shorttitle='LuxAlgo - ICT Silver Bullet', max_lines_count=500, max_boxes_count=500, max_labels_count=500, overlay=true)

# //------------------------------------------------------------------------------
# //Settings
# //-----------------------------------------------------------------------------{                            
# left        = input.int   (    5     ,         ''     ,  minval=1, maxval=20, group='Swings settings (left)')
# showSB      = input.bool (    true   ,    'Show SB session', inline='SB'    , group='Silver Bullet session' )
# col_SB      = input.color(#b2b5be50,       '     '       , inline='SB'    , group='Silver Bullet session' )
# choice      = input.string('Super-Strict',     ''          , inline='fvg'   , group='FVG'
#   , options =['All FVG', 'Only FVG in the same direction of trend', 'Strict', 'Super-Strict']               )
# superstrict = choice == 'Super-Strict'
# iTrend      = choice != 'All FVG' 
# strict      = choice == 'Strict' 
# stricty     = superstrict or strict
# cBullFVG    = input.color (#4dd0e160,        ''         , inline='fvg'    , group='FVG'                   )
# cBearFVG    = input.color (#ffc1b160,        ''         , inline='fvg'    , group='FVG'                   )
# extend      = input.bool  (   true    ,      'extend'     , inline='fvg'    , group='FVG'                   ) 
# opt         = input.string('previous session (similar)','', inline='TG'     , group='Targets          -         Support/Resistance'
#   , options =['previous session (any)', 'previous session (similar)']                                                              )
# prev = opt == 'previous session (any)'
# cSupLine    = input.color (#b22833  ,        ''         , inline='TG'     , group='Targets          -         Support/Resistance')
# cResLine    = input.color (#3e89fa  ,        ''         , inline='TG'     , group='Targets          -         Support/Resistance')
# keep        = input.bool  (true , 'Keep lines (only in [super-]strict mode)', group='Targets          -         Support/Resistance')
# showT       = input.bool  (false, title = 'MSS ~ session'                   , group='Show'                  )
# showZZ      = input.bool  (false, title =    'Trend'                        , group='Show'                  )
# //show_minFr= input.bool  (false, title = 'Minimum Trade Framework'         , group='Show'                  )

# n           = bar_index
# maxSize     = 250
# minT        = syminfo.mintick

# //------------------------------------------------------------------------------
# //UDT's
# //-----------------------------------------------------------------------------{
# type piv 
#     int   b 
#     float p
#     bool br

# type ZZ 
#     int   [] d
#     int   [] x 
#     float [] y 
#     line  [] l

# type FVG 
#     box    box
#     bool   active
#     bool   current

# type actLine 
#     line ln 
#     bool active

# type aPiv
#     piv []GN_swingH    
#     piv []GN_swingL
#     float GN_mnPiv 
#     float GN_mxPiv
#     line[]GN_targHi
#     line[]GN_targLo
#     piv []LN_swingH    
#     piv []LN_swingL
#     float LN_mnPiv 
#     float LN_mxPiv      
#     line[]LN_targHi
#     line[]LN_targLo  
#     piv []AM_swingH
#     piv []AM_swingL  
#     float AM_mnPiv 
#     float AM_mxPiv      
#     line[]AM_targHi
#     line[]AM_targLo
#     piv []PM_swingH
#     piv []PM_swingL
#     float PM_mnPiv 
#     float PM_mxPiv
#     line[]PM_targHi
#     line[]PM_targLo

# //-----------------------------------------------------------------------------}
# //Variables
# //-----------------------------------------------------------------------------{
# var aPiv a   = aPiv.new(
#    GN_swingH = array.new<piv>(1, piv.new(na, na))
#  , GN_swingL = array.new<piv>(1, piv.new(na, na))
#  , GN_mnPiv  = 10e6
#  , GN_mxPiv  = 0
#  , GN_targHi = array.new<line>()  
#  , GN_targLo = array.new<line>() 
#  , LN_swingH = array.new<piv>(1, piv.new(na, na)) 
#  , LN_swingL = array.new<piv>(1, piv.new(na, na))
#  , LN_mnPiv  = 10e6
#  , LN_mxPiv  = 0 
#  , LN_targHi = array.new<line>()  
#  , LN_targLo = array.new<line>() 
#  , AM_swingH = array.new<piv>(1, piv.new(na, na)) 
#  , AM_swingL = array.new<piv>(1, piv.new(na, na))
#  , AM_mnPiv  = 10e6
#  , AM_mxPiv  = 0 
#  , AM_targHi = array.new<line>()  
#  , AM_targLo = array.new<line>() 
#  , PM_swingH = array.new<piv>(1, piv.new(na, na))
#  , PM_swingL = array.new<piv>(1, piv.new(na, na))
#  , PM_mnPiv  = 10e6
#  , PM_mxPiv  = 0 
#  , PM_targHi = array.new<line>()  
#  , PM_targLo = array.new<line>() 
#  )

# var  ZZ           aZZ         = 
#  ZZ.new(
#  array.new < int    >(maxSize,  0), 
#  array.new < int    >(maxSize,  0), 
#  array.new < float  >(maxSize, na),
#  array.new < line   >(maxSize, na)
#  )

# var FVG[] bFVG_bull = array.new<FVG>(
#  1, FVG.new(
#    box    = box.new(na, na, na, na)
#  , active = na
#   )
#  )

# var FVG[] bFVG_bear = array.new<FVG>(
#  1, FVG.new(
#    box    = box.new(na, na, na, na)
#  , active = na
#   )
#  )

# var min  = 10e6
# var max  =  0.
# //var minTrFr = line.new(na, na, na, na, style=line.style_arrow_right, color=color.yellow )
# //var maxTrFr = line.new(na, na, na, na, style=line.style_arrow_left , color=color.fuchsia)

# var hilo  = array.from(0, 10e6)
# var aTrend= array.from(0)
# var l_SB  = array.new<   line>() 
# var highs = array.new<actLine>() 
# var lows  = array.new<actLine>()
# var tab   = table.new(position = position.top_right, columns = 1, rows = 1, bgcolor = color(na), border_width = 1)

# //-----------------------------------------------------------------------------}
# //General calculations
# //-----------------------------------------------------------------------------{
# ph          = ta.pivothigh(left, 1)
# pl          = ta.pivotlow (left, 1)

# //-----------------------------------------------------------------------------}
# //Methods/Functions
# //-----------------------------------------------------------------------------{
# method type(string str) => 
#     ( syminfo.type == 'stock'   and str == 'stock'  ) or 
#      (syminfo.type == 'futures' and str == 'futures') or 
#      (syminfo.type == 'index'   and str == 'index'  ) or 
#      (syminfo.type == 'forex'   and str == 'forex'  ) or 
#      (syminfo.type == 'crypto'  and str == 'crypto' ) or 
#      (syminfo.type == 'fund'    and str == 'fund'   ) 

# method timeSess(string timezone, string session) => time(timeframe.period, session, timezone) 

# //Silver Bullet Periods
# SB_LN_per = "America/New_York".timeSess("0300-0400") // period/session ~ The London Open Silver Bullet ( 3 AM —  4 AM New York local time)  03:00 - 04:00
# SB_AM_per = "America/New_York".timeSess("1000-1100") // period/session ~ The AM  Session Silver Bullet (10 AM — 11 AM New York local time)  10:00 - 11:00
# SB_PM_per = "America/New_York".timeSess("1400-1500") // period/session ~ The PM  Session Silver Bullet ( 2 PM —  3 PM New York local time)  14:00 - 15:00

# is_in_SB  = SB_LN_per or SB_AM_per or SB_PM_per
# strSB     = is_in_SB  and not is_in_SB [1]
# strLN     = SB_LN_per and not SB_LN_per[1]
# strAM     = SB_AM_per and not SB_AM_per[1]
# strPM     = SB_PM_per and not SB_PM_per[1]
# endSB     = not is_in_SB  and is_in_SB [1]
# endLN     = not SB_LN_per and SB_LN_per[1]
# endAM     = not SB_AM_per and SB_AM_per[1]
# endPM     = not SB_PM_per and SB_PM_per[1]

# minimum_trade_framework = 
#  'forex'.type  () ? syminfo.mintick    * 15 * 10 : 
#  'index'.type  () or 
#  'futures'.type() ? syminfo.mintick    * 40 :  0

# method in_out(ZZ aZZ, int d, int x1, float y1, int x2, float y2) =>
#     aZZ.d.unshift(d), aZZ.x.unshift(x2), aZZ.y.unshift(y2), aZZ.d.pop(), aZZ.x.pop(), aZZ.y.pop()
#     if showZZ
#         aZZ.l.unshift(line.new(x1, y1, x2, y2, color= color.new(color.blue, 50))), aZZ.l.pop().delete()

# f_setTrend() =>
#     //
#     MSS_dir = aTrend.get(0)
#     iH = aZZ.d.get(2) ==  1 ? 2 : 1
#     iL = aZZ.d.get(2) == -1 ? 2 : 1
#     //
#     switch
#         // MSS Bullish
#         close > aZZ.y.get(iH) and aZZ.d.get(iH) ==  1 and MSS_dir <  1 =>
#             aTrend.set(0,  1)
#         // MSS Bearish
#         close < aZZ.y.get(iL) and aZZ.d.get(iL) == -1 and MSS_dir > -1 =>
#             aTrend.set(0, -1)

# f_swings(start, end, str, col, min, max) => 
#     //
#     max_bars_back(time, 1000)
#     var int MSS_dir = aTrend.get(0)
#     //
#     x2       = n -1

#     piv[] swingH = na
#     piv[] swingL = na
#     float mnPiv  = na
#     float mxPiv  = na
#     line[]targHi = na 
#     line[]targLo = na 
#     bool  active = na

#     switch str 
#         'GN' => 
#             swingH := a.GN_swingH
#             swingL := a.GN_swingL
#             mnPiv  := a.GN_mnPiv            
#             mxPiv  := a.GN_mxPiv
#             targHi := a.GN_targHi
#             targLo := a.GN_targLo
#             active := is_in_SB
#         'LN' => 
#             swingH := a.LN_swingH            
#             swingL := a.LN_swingL
#             mnPiv  := a.LN_mnPiv            
#             mxPiv  := a.LN_mxPiv              
#             targHi := a.LN_targHi
#             targLo := a.LN_targLo
#             active := SB_LN_per
#         'AM' => 
#             swingH := a.AM_swingH            
#             swingL := a.AM_swingL
#             mnPiv  := a.AM_mnPiv            
#             mxPiv  := a.AM_mxPiv                
#             targHi := a.AM_targHi
#             targLo := a.AM_targLo
#             active := SB_AM_per
#         'PM' => 
#             swingH := a.PM_swingH                    
#             swingL := a.PM_swingL
#             mnPiv  := a.PM_mnPiv            
#             mxPiv  := a.PM_mxPiv                 
#             targHi := a.PM_targHi
#             targLo := a.PM_targLo
#             active := SB_PM_per

#     if start 
#         hilo.set(0,  0  )
#         hilo.set(1, 10e6) 
#         if stricty ? not keep : true

#             while  highs.size() > 0
#                 get=highs.pop()
#                 get.ln.delete()         
#             while   lows.size() > 0
#                 get= lows.pop()
#                 get.ln.delete()  
#             while       targHi.size() > 0
#                 targHi.pop().delete() 
#             while       targLo.size() > 0
#                 targLo.pop().delete() 

#             while       a.GN_targHi.size() > 0
#                 a.GN_targHi.pop().delete() 
#             while       a.LN_targHi.size() > 0
#                 a.LN_targHi.pop().delete() 
#             while       a.AM_targHi.size() > 0
#                 a.AM_targHi.pop().delete() 
#             while       a.PM_targHi.size() > 0
#                 a.PM_targHi.pop().delete() 

#             while       a.GN_targLo.size() > 0
#                 a.GN_targLo.pop().delete() 
#             while       a.LN_targLo.size() > 0
#                 a.LN_targLo.pop().delete() 
#             while       a.AM_targLo.size() > 0
#                 a.AM_targLo.pop().delete() 
#             while       a.PM_targLo.size() > 0
#                 a.PM_targLo.pop().delete() 

#     if active 
#         hilo.set(0, math.max(hilo.get(0), high))
#         hilo.set(1, math.min(hilo.get(1), low ))

#     if ph 
#         if ph > mxPiv
#             mxPiv := ph
#         if swingH.size() > 0
#             for i      = swingH.size() -1 to 0
#                 get    = swingH.get(i)
#                 if ph >= get.p
#                     swingH.remove(i)
#         swingH.unshift(piv.new(n -1, ph))    

#         if str == 'GN' or str == 'LN'   
#             dir  = aZZ.d.get (0) 
#             x1   = aZZ.x.get (0) 
#             y1   = aZZ.y.get (0) 
#             y2   =    nz(high[1])
#             //
#             if dir <  1  // if previous point was a pl, add, and change direction ( 1)
#                 aZZ.in_out( 1, x1, y1, x2, y2)
#             else
#                 if dir ==  1 and ph > y1 
#                     aZZ.x.set(0, x2), aZZ.y.set(0, y2)    
#                     if showZZ
#                         aZZ.l.get(0).set_xy2  (x2 ,  y2)  
#     if pl
#         if pl < mnPiv
#             mnPiv := pl    
#         if swingL.size() > 0
#             for i      = swingL.size() -1 to 0
#                 get    = swingL.get(i)
#                 if pl <= get.p
#                     swingL.remove(i)
#         swingL.unshift(piv.new(n -1, pl))
#         //
#         if str == 'GN' or str == 'LN'   
#             dir  = aZZ.d.get (0) 
#             x1   = aZZ.x.get (0) 
#             y1   = aZZ.y.get (0) 
#             y2   =    nz(low [1])
#             //
#             if dir > -1  // if previous point was a ph, add, and change direction (-1)
#                 aZZ.in_out(-1, x1, y1, x2, y2)
#             else
#                 if dir == -1 and pl < y1 
#                     aZZ.x.set(0, x2), aZZ.y.set(0, y2)          
#                     if showZZ
#                         aZZ.l.get(0).set_xy2  (x2 , y2)                         
#     //
#     iH = aZZ.d.get(2) ==  1 ? 2 : 1
#     iL = aZZ.d.get(2) == -1 ? 2 : 1
#     //
#     switch
#         // MSS Bullish
#         close > aZZ.y.get(iH) and aZZ.d.get(iH) ==  1 and MSS_dir <  1 =>
#             MSS_dir :=  1 
#             if active and showT
#                 line.new(aZZ.x.get(iH), aZZ.y.get(iH), n, aZZ.y.get(iH), color=cResLine, width=2)

#         // MSS Bearish
#         close < aZZ.y.get(iL) and aZZ.d.get(iL) == -1 and MSS_dir > -1 =>
#             MSS_dir := -1 
#             if active and showT
#                 line.new(aZZ.x.get(iL), aZZ.y.get(iL), n, aZZ.y.get(iL), color=cSupLine, width=2)

#     if end
#         sz  = swingH.size()
#         if sz > 0
#             for i = 0 to sz -1
#                 y = swingH.get(i).p
#                 if y > (stricty ? min : hilo.get(0))
#                     targHi.unshift(line.new(swingH.get(i).b, y, n, y, color=cResLine))
#                     highs.unshift(actLine.new(line.new(   n, y, n, y, color=cResLine), true))

#         sz := swingL.size()
#         if sz > 0
#             for i = 0 to sz -1
#                 y = swingL.get(i).p
#                 if y < (stricty ? max : hilo.get(1))
#                     targLo.unshift(line.new(swingL.get(i).b, y, n, y, color=cSupLine))
#                     lows.unshift(actLine.new(line.new(    n, y, n, y, color=cSupLine), true))

#         swingH.clear()     
#         swingL.clear()     

#         mnPiv := 10e6
#         mxPiv := 0

#     if showZZ
#         if ph or pl
#             aZZ.l.get(0).set_color(MSS_dir == 1 ? cResLine : cSupLine)

#     aTrend.set(0, MSS_dir)

# //-------------------------------------------}
# //Execution
# //-------------------------------------------}
# f_setTrend()

# trend    = aTrend.get(0)

# //Targets
# targetHi = false
# targetLo = false

# hSz  = highs.size() 
# if hSz > 200
#     highs.pop().ln.delete()

# hSz := highs.size() 

# if hSz > 0
#     for i = 0 to hSz -1 
#         get = highs.get(i)
#         if get.active
#             get.ln.set_x2(n)
#             if high > get.ln.get_y2() 
#                 get.active := false
#                 targetHi   := true
# lSz  = lows.size() 
# if lSz > 200
#     lows.pop().ln.delete()

# lSz := lows.size() 

# if lSz > 0
#     for i = 0 to lSz -1 
#         get = lows.get(i)
#         if get.active
#             get.ln.set_x2(n)
#             if low  < get.ln.get_y2() 
#                 get.active := false
#                 targetLo   := true

# if l_SB.size() > 100
#     l_SB.pop().delete()

# // SB session vLines & 'lock' previous FVG boxes
# if strSB

#     min := 10e6
#     max :=  0.

#     if showSB
#         l_SB.unshift(line.new(n, close, n, close + minT
#                    , color= col_SB, extend=extend.both))

#     for i = 0 to bFVG_bull.size  ( ) -1
#         get  =   bFVG_bull.get   (i)
#         if n >  get.box.get_right( ) -1
#             if  get.current == true
#                 get.current := false
#     for i = 0 to bFVG_bear.size  ( ) -1
#         get  =   bFVG_bear.get   (i)
#         if n >  get.box.get_right( ) -1
#             if  get.current == true
#                 get.current := false

# //FVG's
# if is_in_SB
#     trend   := aTrend.get(0)
#     if iTrend
#         switch trend 
#             //bullish
#             1 => 
#                 if low  > high[2]
#                     bFVG_bull.unshift( 
#                       FVG.new(
#                        box     = box.new(
#                        n-2, low, n, high[2]
#                       ,border_color=color(na)
#                       ,bgcolor = cBullFVG)
#                      , active  = false
#                      , current = true
#                       )
#                      )
#             //bearish
#             => 
#                 if high < low [2]
#                     bFVG_bear.unshift( 
#                       FVG.new(
#                        box     = box.new(
#                        n-2, low[2], n, high  
#                       ,border_color=color(na)
#                       ,bgcolor = cBearFVG)
#                      , active  = false
#                      , current = true
#                       )
#                      )
#     else 
#         if low  > high[2]
#             bFVG_bull.unshift( 
#               FVG.new(
#                box     = box.new(
#                n  , low, n, high[2]
#               ,border_color=color(na)
#               ,bgcolor = cBullFVG)
#              , active  = false
#              , current = true
#               )
#              )

#         if high < low [2]
#             bFVG_bear.unshift( 
#               FVG.new(
#                box     = box.new(
#                n  , low[2], n, high
#               ,border_color=color(na)
#               ,bgcolor = cBearFVG)
#              , active  = false
#              , current = true
#               )
#              )

# if endSB
#     if showSB 
#         l_SB.unshift(line.new(n, close, n, close + minT
#                    , color= col_SB, extend=extend.both))

# if bFVG_bull.size() > 0
#     for i = 0 to bFVG_bull.size     ( ) -1 
#         get   =  bFVG_bull.get      (i)
#         bLeft =  get. box.get_left  ( )
#         bTop  =  get. box.get_top   ( )
#         bBot  =  get. box.get_bottom( )            
#         if n  -  bLeft < 1000
#             if get.current 
#                 if is_in_SB 
#                     if close <    bBot 
#                         if superstrict 
#                             get.current  := false                           
#                             get.box.set_bgcolor(color.new(color.blue, 100))
#                             get.box.set_right(bLeft)
#                         if superstrict or strict                     
#                             get.active  := false
#                     else
#                         if extend                                          
#                             if get.active 
#                                 //update right when extend
#                                 get.box.set_right(n)
#                     //trigger retrace -> activated
#                     if not get.active 
#                         if low  < bTop and close > bBot
#                             get.active := true  
#                             if extend
#                                 get.box.set_right(n)                            
#                 //if last bar of session and no retrace or close < bottom -> FVG invisible
#                 if endSB 
#                     if get.active 
#                         if strict
#                             if close < bBot // needs to be above box bottom
#                                 get.active := false
#                         if superstrict 
#                             if close < bTop // needs to be above box top
#                                 get.active := false
#                     //All FVG's who are not retraced (activated) are made invisible
#                     if not get.active 
#                         get.box.set_bgcolor(color.new(color.blue, 100))
#                         get.box.set_right(bLeft)

#                     if get.active 
#                         min := math.min(min, bBot + minimum_trade_framework)
#                         if extend
#                             get.box.set_right(n)    

#                 if endSB[1]
#                     get.active := false
#                     //if show_minFr
#                     //    minTrFr.set_xy1(n -1, min - minimum_trade_framework)                    
#                     //    minTrFr.set_xy2(n -1,       min                    )

# if bFVG_bear.size() > 0
#     for i = 0 to bFVG_bear.size      ( ) -1 
#         get   =  bFVG_bear.get       (i)                     
#         bLeft =  get.box.  get_left  ( )
#         bTop  =  get.box.  get_top   ( )            
#         bBot  =  get.box.  get_bottom( )            
#         if n  -  bLeft   <    1000            
#             if get.current 
#                 if is_in_SB 
#                     if close >    bTop 
#                         if superstrict 
#                             get.current  := false   
#                             get.box.set_bgcolor(color.new(color.blue, 100))
#                             get.box.set_right(bLeft)                                     
#                         if superstrict or strict                     
#                             get.active  := false
#                     else // if close < bTop
#                         if extend
#                             if get.active 
#                                 //update right when extend
#                                 get.box.set_right(n)
#                     //trigger retrace -> activated   
#                     if not get.active
#                         if high > bBot and close < bTop
#                             get.active := true                                 
#                             if extend
#                                 get.box.set_right(n)
#                 //if last bar of session and no retrace -> FVG invisible
#                 if endSB 
#                     if get.active 
#                         if strict
#                             if close > bTop // needs to be below box top
#                                 get.active := false
#                         if superstrict
#                             if close > bBot // needs to be below box bottom
#                                 get.active := false
#                     //All FVG's who are not retraced (activated) are made invisible
#                     if not get.active 
#                         get.box.set_bgcolor(color.new(color.blue, 100))
#                         get.box.set_right(bLeft)

#                     if get.active 
#                         max := math.max(max, bTop - minimum_trade_framework)
#                         if extend
#                             get.box.set_right(n)    

#                 if endSB[1]
#                     get.active := false
#                     //if show_minFr
#                     //    maxTrFr.set_xy1(n -1,       max                    )
#                     //    maxTrFr.set_xy2(n -1, max + minimum_trade_framework)                    

# if prev
#     f_swings(strSB, endSB, 'GN', col_SB, min, max)
# else
#     f_swings(strLN, endLN, 'LN', col_SB, min, max)
#     f_swings(strAM, endAM, 'AM', col_SB, min, max)
#     f_swings(strPM, endPM, 'PM', col_SB, min, max)

# //-------------------------------------------}
# //Plotchar/table
# //-------------------------------------------}
# tfs = (60 / (timeframe.in_seconds(timeframe.period) / 60)) / 2

# plotchar(not na(SB_LN_per) and na(SB_LN_per[1]) and showSB
#  , title= '3-4 AM' , location=location.top, text= '3-4 AM\nNY', color=color(na)
#  , textcolor=col_SB, offset= +tfs)

# plotchar(not na(SB_AM_per) and na(SB_AM_per[1]) and showSB
#  , title='10-11 AM', location=location.top, text='10-11 AM\nNY', color=color(na)
#  , textcolor=col_SB, offset= +tfs)

# plotchar(not na(SB_PM_per) and na(SB_PM_per[1]) and showSB
#  , title= '2-3 PM' , location=location.top, text= '2-3 PM\nNY', color=color(na)
#  , textcolor=col_SB, offset= +tfs)

# plotchar(targetHi ? high : na, 'target high', '•', location.abovebar, color=cResLine, size=size.small)     
# plotchar(targetLo ? low  : na, 'target low' , '•', location.belowbar, color=cSupLine, size=size.small)     

# if barstate.islast
#     if timeframe.in_seconds(timeframe.period) > 15 * 60
#         table.cell(tab, 0, 0, text = 'Please use a timeframe <= 15 minutes', text_color=#FF0000)

# //-------------------------------------------}