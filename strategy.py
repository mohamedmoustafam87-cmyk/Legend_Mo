from config import MIN_SCORE_THRESHOLD, MAX_ALLOWABLE_RSI
from risk import calculate_risk_management
from indicators import analyze_candlesticks


def evaluate_stock_strategy(df, ticker_symbol, min_score=MIN_SCORE_THRESHOLD):

    try:

        # ==========================================================
        # Basic Validation
        # ==========================================================

        if df is None or len(df) < 220:
            return None

        latest = df.iloc[-1]
        prev = df.iloc[-2]

        required_columns = [
            "Close",
            "MA_200",
            "EMA_20",
            "EMA_50",
            "RSI_14",
            "ADX",
            "MACD",
            "MACD_signal",
            "ATR",
            "Volume",
            "Vol_SMA20",
            "Resistance_20",
            "Support_20"
        ]

        for column in required_columns:

            if column not in df.columns:
                return None

            if (
                latest[column] != latest[column]
                or prev[column] != prev[column]
            ):
                return None

        # ==========================================================
        # Current Values
        # ==========================================================

        close_price = float(latest["Close"])

        ma200 = float(latest["MA_200"])

        ema20 = float(latest["EMA_20"])

        ema50 = float(latest["EMA_50"])

        rsi = float(latest["RSI_14"])

        adx = float(latest["ADX"])

        prev_adx = float(prev["ADX"])

        macd = float(latest["MACD"])

        macd_signal = float(
            latest["MACD_signal"]
        )

        prev_macd = float(prev["MACD"])

        prev_signal = float(
            prev["MACD_signal"]
        )

        atr = float(latest["ATR"])

        volume = float(latest["Volume"])

        vol_sma20 = float(
            latest["Vol_SMA20"]
        )

        resistance = float(
            latest["Resistance_20"]
        )

        support = float(
            latest["Support_20"]
        )

        # ==========================================================
        # Validation & Strict RSI Overbought Filter (Anti-Correction)
        # ==========================================================

        if (
            close_price <= 0
            or ma200 <= 0
            or ema20 <= 0
            or ema50 <= 0
            or atr <= 0
            or resistance <= 0
            or support <= 0
        ):
            return None

        # فلترة قاسية لمنع التشبع الشرائي والدخول في قمم متصححة
        if rsi > MAX_ALLOWABLE_RSI:
            return None

        # ==========================================================
        # EMA50 Slope
        # ==========================================================

        if len(df) >= 11:

            ema50_10_days_ago = float(
                df["EMA_50"].iloc[-11]
            )

            if ema50_10_days_ago > 0:

                ema50_slope = (
                    (ema50 - ema50_10_days_ago)
                    / ema50_10_days_ago
                ) * 100

            else:

                ema50_slope = 0

        else:

            ema50_slope = 0

        # ==========================================================
        # MA200 Slope
        # ==========================================================

        if len(df) >= 21:

            ma200_20_days_ago = float(
                df["MA_200"].iloc[-21]
            )

            if ma200_20_days_ago > 0:

                ma200_slope = (
                    (ma200 - ma200_20_days_ago)
                    / ma200_20_days_ago
                ) * 100

            else:

                ma200_slope = 0

        else:

            ma200_slope = 0

        # ==========================================================
        # EMA20 Slope
        # ==========================================================

        if len(df) >= 6:

            ema20_5_days_ago = float(
                df["EMA_20"].iloc[-6]
            )

            if ema20_5_days_ago > 0:

                ema20_slope = (
                    (ema20 - ema20_5_days_ago)
                    / ema20_5_days_ago
                ) * 100

            else:

                ema20_slope = 0

        else:

            ema20_slope = 0

        # ==========================================================
        # MACD Conditions
        # ==========================================================

        bullish_macd_cross = (
            prev_macd <= prev_signal
            and macd > macd_signal
        )

        macd_positive = (
            macd > macd_signal
            and macd > 0
        )

        # ==========================================================
        # Volume Ratio
        # ==========================================================

        volume_ratio = (
            volume / vol_sma20
            if vol_sma20 > 0
            else 0
        )

        # ==========================================================
        # Breakout
        # ==========================================================

        breakout = (
            close_price > resistance
        )

        # ==========================================================
        # Distance From EMA20
        # ==========================================================

        distance_from_ema = (
            (close_price - ema20)
            / ema20
        ) * 100

        # ==========================================================
        # Candlestick Confirmation
        # ==========================================================

        candle_reasons = analyze_candlesticks(
            df
        )

        # ==========================================================
        # Overall Current Market Score
        # ==========================================================

        score = 0

        bd_trend = 0
        bd_adx = 0
        bd_rsi = 0
        bd_macd = 0
        bd_volume = 0
        bd_breakout = 0
        bd_candles = 0

        reasons = []

        # أسباب غائبة (عرض فقط): نفس شروط النقاط لكن للحالة اللي ماخدتش نقاط.
        # مجموع نقاط المؤيدة + الغائبة = 80 (score_max) بدون أي تغيير في الحساب.
        missing_reasons = []

        if close_price > ma200:

            score += 10
            bd_trend += 10

            reasons.append(
                "✅ السعر أعلى من متوسط 200 يوم"
            )

        else:

            missing_reasons.append(
                f"❌ السعر تحت متوسط 200 يوم ({ma200:.2f}) — 10 نقاط غائبة"
            )

        if ma200_slope > 0:

            score += 5
            bd_trend += 5

            reasons.append(
                f"📈 MA200 صاعد ({ma200_slope:+.1f}%)"
            )

        else:

            missing_reasons.append(
                f"❌ MA200 هابط أو مسطح ({ma200_slope:+.1f}%) — 5 نقاط غائبة"
            )

        if ema20 > ema50:

            score += 10
            bd_trend += 10

            reasons.append(
                "📈 EMA20 أعلى من EMA50"
            )

        else:

            missing_reasons.append(
                f"❌ EMA20 تحت EMA50 ({ema20:.2f} < {ema50:.2f}) — 10 نقاط غائبة"
            )

        if ema50_slope > 0:

            score += 5
            bd_trend += 5

            reasons.append(
                f"📈 EMA50 صاعد ({ema50_slope:+.1f}%)"
            )

        else:

            missing_reasons.append(
                f"❌ EMA50 هابط أو مسطح ({ema50_slope:+.1f}%) — 5 نقاط غائبة"
            )

        if (
            adx > 25
            and adx > prev_adx
        ):

            score += 10
            bd_adx += 10

            reasons.append(
                f"💪 اتجاه قوي ومتزايد (ADX: {adx:.1f})"
            )

        elif adx > 20:

            score += 5
            bd_adx += 5

            reasons.append(
                f"📊 قوة اتجاه مقبولة (ADX: {adx:.1f})"
            )

            missing_reasons.append(
                f"⚠️ الاتجاه مش متزايد (ADX: {adx:.1f}) — 5 نقاط غائبة"
            )

        else:

            missing_reasons.append(
                f"❌ اتجاه ضعيف (ADX: {adx:.1f} أقل من 20) — 10 نقاط غائبة"
            )

        if 50 <= rsi <= 65:

            score += 10
            bd_rsi += 10

            reasons.append(
                f"🔥 RSI مناسب للزخم ({rsi:.1f})"
            )

        elif 45 <= rsi < 50:

            score += 5
            bd_rsi += 5

            reasons.append(
                f"⚠️ RSI ضعيف نسبيًا ({rsi:.1f})"
            )

            missing_reasons.append(
                f"⚠️ RSI تحت نطاق الزخم 50-65 ({rsi:.1f}) — 5 نقاط غائبة"
            )

        elif rsi < 40:

            score += 5
            bd_rsi += 5

            reasons.append(
                f"⚠️ RSI في مناطق التجميع ({rsi:.1f})"
            )

            missing_reasons.append(
                f"⚠️ RSI في مناطق التجميع مش زخم صاعد ({rsi:.1f}) — 5 نقاط غائبة"
            )

        else:

            missing_reasons.append(
                f"❌ RSI خارج نطاق الزخم ({rsi:.1f}) — 10 نقاط غائبة"
            )

        if bullish_macd_cross:

            score += 10
            bd_macd += 10

            reasons.append(
                "🚀 MACD Bullish Cross"
            )

        elif macd_positive:

            score += 5
            bd_macd += 5

            reasons.append(
                "📈 MACD إيجابي"
            )

            missing_reasons.append(
                "⚠️ MACD إيجابي بدون تقاطع صاعد — 5 نقاط غائبة"
            )

        else:

            missing_reasons.append(
                "❌ MACD سلبي — مفيش تقاطع صاعد (10 نقاط غائبة)"
            )

        if volume_ratio >= 1.5:

            score += 10
            bd_volume += 10

            reasons.append(
                f"💥 حجم تداول قوي ({volume_ratio:.1f}x المتوسط)"
            )

        elif volume_ratio >= 1.0:

            score += 5
            bd_volume += 5

            reasons.append(
                f"📊 حجم تداول جيد ({volume_ratio:.1f}x المتوسط)"
            )

            missing_reasons.append(
                f"⚠️ الحجم {volume_ratio:.1f}x المتوسط، مش فوق 1.5x — 5 نقاط غائبة"
            )

        else:

            missing_reasons.append(
                f"❌ حجم تداول ضعيف ({volume_ratio:.1f}x المتوسط) — 10 نقاط غائبة"
            )

        if breakout:

            score += 5
            bd_breakout += 5

            reasons.append(
                "🎯 السعر اخترق مقاومة الـ20 جلسة"
            )

        else:

            missing_reasons.append(
                f"❌ السعر لم يخترق مقاومة الـ20 جلسة ({resistance:.2f}) — 5 نقاط غائبة"
            )

        if candle_reasons:

            score += min(
                len(candle_reasons) * 5,
                5
            )
            bd_candles += min(
                len(candle_reasons) * 5,
                5
            )

            reasons.extend(
                candle_reasons
            )

        else:

            missing_reasons.append(
                "❌ مفيش شموع تأكيد إيجابية — 5 نقاط غائبة"
            )

        score = min(
            score,
            100
        )

        # Score breakdown for the app dashboard (same conditions and weights as above, no logic change)
        score_breakdown = [
            {"name": "الاتجاه والمتوسطات", "value": bd_trend, "max": 30},
            {"name": "قوة الاتجاه ADX", "value": bd_adx, "max": 10},
            {"name": "زخم RSI", "value": bd_rsi, "max": 10},
            {"name": "زخم MACD", "value": bd_macd, "max": 10},
            {"name": "حجم التداول", "value": bd_volume, "max": 10},
            {"name": "اختراق المقاومة", "value": bd_breakout, "max": 5},
            {"name": "الشموع اليابانية", "value": bd_candles, "max": 5},
        ]
        score_max = 80

        # ==========================================================
        # 1 MONTH FORECAST SCORE
        # ==========================================================

        forecast_1m_score = 0

        if ema20 > ema50:
            forecast_1m_score += 15

        if ema20_slope > 0:
            forecast_1m_score += 10

        if ema50_slope > 0:
            forecast_1m_score += 10

        if close_price > ma200:
            forecast_1m_score += 10

        if adx > 25 and adx > prev_adx:
            forecast_1m_score += 15

        elif adx > 20:
            forecast_1m_score += 8

        if 50 <= rsi <= 65:
            forecast_1m_score += 10

        elif 45 <= rsi < 50:
            forecast_1m_score += 5

        if bullish_macd_cross:
            forecast_1m_score += 15

        elif macd_positive:
            forecast_1m_score += 8

        if volume_ratio >= 1.5:
            forecast_1m_score += 10

        elif volume_ratio >= 1.0:
            forecast_1m_score += 5

        # ==========================================================
        # 2 MONTH FORECAST SCORE
        # ==========================================================

        forecast_2m_score = 0

        if close_price > ma200:
            forecast_2m_score += 15

        if ma200_slope > 0:
            forecast_2m_score += 15

        if ema20 > ema50:
            forecast_2m_score += 10

        if ema50_slope > 0:
            forecast_2m_score += 15

        if adx > 25 and adx > prev_adx:
            forecast_2m_score += 15

        elif adx > 20:
            forecast_2m_score += 8

        if 50 <= rsi <= 65:
            forecast_2m_score += 10

        elif 45 <= rsi < 50:
            forecast_2m_score += 5

        if macd_positive:
            forecast_2m_score += 10

        elif bullish_macd_cross:
            forecast_2m_score += 8

        if volume_ratio >= 1.5:
            forecast_2m_score += 10

        elif volume_ratio >= 1.0:
            forecast_2m_score += 5

        forecast_1m_score = min(
            forecast_1m_score,
            100
        )

        forecast_2m_score = min(
            forecast_2m_score,
            100
        )

        if forecast_1m_score >= 85:
            forecast_1m_status = "🔥 ترشيح قوي للشهر القادم"
        elif forecast_1m_score >= 70:
            forecast_1m_status = "🟢 ترشيح جيد للشهر القادم"
        elif forecast_1m_score >= 55:
            forecast_1m_status = "🟡 مراقبة للشهر القادم"
        else:
            forecast_1m_status = "🔴 ترشيح ضعيف للشهر القادم"

        if forecast_2m_score >= 85:
            forecast_2m_status = "🔥 ترشيح قوي للشهرين القادمين"
        elif forecast_2m_score >= 70:
            forecast_2m_status = "🟢 ترشيح جيد للشهرين القادمين"
        elif forecast_2m_score >= 55:
            forecast_2m_status = "🟡 مراقبة للشهرين القادمين"
        else:
            forecast_2m_status = "🔴 ترشيح ضعيف للشهرين القادمين"

        if (
            forecast_1m_score >= 65
            and forecast_2m_score >= 65
        ):
            trend_status = "🟢 اتجاه حالي داعم للشهر والشهرين القادمين"
        elif forecast_1m_score >= 65:
            trend_status = "🟢 Setup أقوى للشهر القادم"
        elif forecast_2m_score >= 65:
            trend_status = "🟢 Setup أقوى للشهرين القادمين"
        else:
            trend_status = "🟡 Setup متوسط ويحتاج متابعة"

        # ==========================================================
        # Realistic Entry Analysis
        # ==========================================================

        max_allowed_drop = close_price * 0.985
        realistic_support = max(support, max_allowed_drop)

        ideal_entry = round(realistic_support, 2)
        entry_high = round(close_price, 2)

        overextended = (
            distance_from_ema > 25
        )

        too_far_below_ema = (
            distance_from_ema < -10
        )

        if overextended:
            entry_status = "🟡 WAIT - السعر ممتد فوق EMA20"
        elif too_far_below_ema:
            entry_status = "🟡 WAIT - السعر بعيد عن المتوسطات"
        else:
            entry_status = "🟢 BUY - سعر الدخول قريب ومرتبط بالزخم الحالي"

        # أسهم تحت حد الترشيح لا تُعرض كفرصة شراء أبدًا
        if score < MIN_SCORE_THRESHOLD:
            entry_status = "🟡 WAIT - الدرجة أقل من حد الترشيح"

        # ==========================================================
        # Risk Management
        # كل الحسابات (الوقف/الأهداف/الكمية/نسبة الوقف) من نقطة
        # الدخول المقترحة نفسها، مش من سعر الإغلاق — أساس واحد
        # للصفقة كما هو معتمد من المستخدم.
        # ==========================================================

        risk = calculate_risk_management(
            ideal_entry,
            atr,
            support
        )

        if risk is None:
            return None

        stop_loss = float(
            risk["stop_loss"]
        )

        if stop_loss >= ideal_entry:
            return None

        # ==========================================================
        # Expected Timeframe Calculation for TP1 & TP2 (Based on ATR)
        # ==========================================================

        distance_tp1 = risk["tp1"] - ideal_entry
        distance_tp2 = risk["tp2"] - ideal_entry

        daily_speed = atr if atr > 0 else (ideal_entry * 0.02)
        effective_speed = daily_speed * 1.2 if adx > 25 else daily_speed

        sessions_tp1 = max(1, round(distance_tp1 / effective_speed))
        sessions_tp2 = max(1, round(distance_tp2 / effective_speed))

        days_tp1_text = f"تقريباً {sessions_tp1} جلسات ({max(1, sessions_tp1 // 5)} أسبوع)" if sessions_tp1 >= 5 else f"تقريباً {sessions_tp1} جلسات تداول"
        days_tp2_text = f"تقريباً {sessions_tp2} جلسات ({max(1, sessions_tp2 // 5)} أسابيع)" if sessions_tp2 >= 5 else f"تقريباً {sessions_tp2} جلسات تداول"

        # ==========================================================
        # Smart Exit Strategy & Timing (توقيت وإشارات الخروج)
        # ==========================================================
        
        exit_signals = []

        # سهم أقل من 0.5 ج.م: التقريب لخانتين عشريتين قد يلغي فروق المستويات المعروضة
        if close_price < 0.50:
            exit_signals.append(
                "⚠️ سعر السهم أقل من 0.50 ج.م — عرض رقمين عشريين قد يجعل مستويات الدخول والوقف والأهداف غير دقيقة؛ راجع المستويات على شاشة التداول قبل تنفيذ أي أمر"
            )
        
        # 1. مراقبة التشبع الشرائي (منطقة جني الأرباح المبكرة)
        if rsi >= 75:
            exit_signals.append("⚠️ RSI ممتد (>75) - يفضل جني أرباح جزئي")
        elif rsi >= 80:
            exit_signals.append("🚨 تشبع شرائي خطير (>80) - ينصح بالخروج وجني الأرباح فوراً")
            
        # 2. مراقبة كسر الاتجاه القريب أو المتوسطات
        if close_price < ema20:
            exit_signals.append("🔴 السعر كسر متوسط EMA20 هبوطاً - إشارة خروج/حماية أرباح")
            
        # 3. الاقتراب من المقاومة الكبرى
        if close_price >= (resistance * 0.98):
            exit_signals.append("🎯 السعر يقترب بشدة من المقاومة الرئيسية - راقب جني الأرباح")

        # 4. قياس مساحة الصعود حتى المقاومة مقابل حجم المخاطرة
        # من نقطة الدخول المقترحة (الدعم الواقعي) لا من سعر الإغلاق،
        # وبنفس وقف الخسارة المعروض. قياس معروض فقط - لا استبعاد
        # تلقائي بسبب وجود مقاومة. لو المقاومة عند نقطة الدخول أو
        # تحتها فهي غير مقيّدة للصفقة: لا يُحسب الرقم (قيمة فارغة).
        risk_from_entry = ideal_entry - stop_loss

        resistance_room_r = None

        if (
            resistance > ideal_entry
            and risk_from_entry > 0
        ):
            resistance_room_r = round(
                (resistance - ideal_entry) / risk_from_entry,
                2
            )

            reasons.append(
                f"📏 مساحة الصعود من نقطة الدخول المقترحة حتى "
                f"المقاومة تعادل {resistance_room_r:.1f}x من المخاطرة"
            )

            if resistance < risk["tp1"]:
                exit_signals.append(
                    f"⚠️ المقاومة ({resistance:.2f}) أقرب من الهدف الأول - "
                    f"مساحة الصعود من الدخول المقترح تعادل "
                    f"{resistance_room_r:.1f}x من المخاطرة"
                )

        if not exit_signals:
            exit_strategy_text = "🟢 الوضع آمن - استمر في الاحتفاظ حتى تحقيق الأهداف (TP1 / TP2)"
        else:
            exit_strategy_text = " | ".join(exit_signals)

        # ==========================================================
        # Final Recommendation
        # ==========================================================

        if min_score is not None and score < min_score:
            return None
        elif score >= 80 and forecast_1m_score >= 70:
            recommendation = "🔥 شراء قوي جداً"
        elif score >= 70:
            recommendation = "🟢 فرصة شراء قوية"
        elif score >= 60:
            recommendation = "🟡 فرصة شراء جيدة"
        else:
            recommendation = "🟡 WATCH"

        # ==========================================================
        # Return Result
        # ==========================================================

        return {
            "ticker": ticker_symbol.replace(".CA", ""),
            "below_threshold": score < MIN_SCORE_THRESHOLD,
            "price": round(close_price, 2),
            "score": score,
            "score_breakdown": score_breakdown,
            "score_max": score_max,
            "rec": recommendation,
            "trend_status": trend_status,
            "forecast_1m_score": forecast_1m_score,
            "forecast_2m_score": forecast_2m_score,
            "forecast_1m_status": forecast_1m_status,
            "forecast_2m_status": forecast_2m_status,
            "entry_status": entry_status,
            "distance_from_ema": round(distance_from_ema, 2),
            "ideal_entry": ideal_entry,
            "entry_high": entry_high,
            "ma200_slope": round(ma200_slope, 2),
            "ema50_slope": round(ema50_slope, 2),
            "atr": round(atr, 2),
            "support": round(support, 2),
            "resistance": round(resistance, 2),
            "resistance_room_r": resistance_room_r,
            "volume_ratio": round(volume_ratio, 2),
            "stop_loss": risk["stop_loss"],
            "stop_loss_pct": risk.get("stop_loss_pct", 0),
            "shares": risk["shares"],
            "position_value": risk["position_value"],
            "actual_risk": risk["actual_risk"],
            "risk_per_share": risk["risk_per_share"],
            "tp1": risk["tp1"],
            "days_tp1_text": days_tp1_text,
            "tp2": risk["tp2"],
            "days_tp2_text": days_tp2_text,
            "rr1": risk["rr1"],
            "rr2": risk["rr2"],
            "reasons": reasons,
            "missing_reasons": missing_reasons,
            "exit_strategy": exit_strategy_text
        }

    except (
        TypeError,
        ValueError,
        KeyError,
        IndexError,
        ZeroDivisionError
    ):
        return None