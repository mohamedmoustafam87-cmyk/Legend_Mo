import pandas as pd
from scanner import get_stock_data
from indicators import calculate_indicators

# قائمة محفظتك المحدثة مع الكميات وأسعار التكلفة
MY_PORTFOLIO = {
    "EGAL": {"shares": 16, "buy_price": 295.30},
    "NIPH": {"shares": 75, "buy_price": 344.14},
    "KORA": {"shares": 1430, "buy_price": 6.70},
    "GTWL": {"shares": 124, "buy_price": 197.859},
    "MILS": {"shares": 44, "buy_price": 207.65},
    "ACGC": {"shares": 750, "buy_price": 13.97164},
    "SPMD": {"shares": 10000, "buy_price": 0.52},
    "MASR": {"shares": 1104, "buy_price": 8.28},
    "SIPC": {"shares": 614, "buy_price": 6.51},
    "ETEL": {"shares": 1, "buy_price": 141.1338},
    "ALCN": {"shares": 145, "buy_price": 35.133},
    "EXPA": {"shares": 264, "buy_price": 15.849},
}


def _price_only_result(ticker, info):
    """
    بديل للأسهم اللي Yahoo مالهاش بيانات (زي KORA و GTWL): بياخد آخر سعر
    إغلاق من ملف egx-closes ويحسب المكسب/الخسارة بس. أي مشكلة = None
    والبوت يكمل زي الأول (السهم بيتخطى).
    """
    try:
        from scanner import _load_egx_closes, safe_float

        date_str, rows = _load_egx_closes()

        if not date_str or not rows:
            return None

        row = rows.get(str(ticker).strip().upper())

        if row is None:
            return None

        file_date = pd.Timestamp(date_str).normalize()
        today = pd.Timestamp.now(tz="Africa/Cairo").tz_localize(None).normalize()

        # الملف لازم يكون حديث (آخر 7 أيام) وماينفعش يكون في المستقبل
        if file_date > today or (today - file_date).days > 7:
            return None

        close_price = safe_float(row.get("close"))

        if close_price is None or close_price <= 0:
            return None

        shares = info["shares"]
        buy_price = info["buy_price"]

        return {
            "ticker": ticker,
            "shares": shares,
            "buy_price": buy_price,
            "price": round(close_price, 2),
            "pnl_egp": round((close_price - buy_price) * shares, 2),
            "pnl_pct": round(((close_price - buy_price) / buy_price) * 100, 2),
            "current_value": round(close_price * shares, 2),
            "advice": "احتفاظ ومراقبة 🟡",
            "reason": f"سعر إغلاق البورصة بتاريخ {date_str} فقط (مفيش تاريخ كافي للتحليل الفني).",
        }

    except Exception as e:
        print(f"⚠️ سعر الملف غير متاح للسهم {ticker}: {e}")
        return None


def analyze_user_portfolio():
    """
    فحص وتحليل أسهم محفظة المستخدم الجديدة بناءً على أحدث إغلاق مسجل وإعطاء نصيحة ذكية.
    """
    portfolio_results = []

    for ticker, info in MY_PORTFOLIO.items():
        try:
            symbol_full = f"{ticker}.CA"
            df, data_source = get_stock_data(symbol_full)

            if df is None or df.empty:
                # مفيش تاريخ من Yahoo: لو السهم في ملف إغلاق البورصة،
                # نعرض السعر والمكسب/الخسارة بس (من غير مؤشرات).
                fallback = _price_only_result(ticker, info)
                if fallback is not None:
                    portfolio_results.append(fallback)
                else:
                    print(f"⚠️ تحذير: لم يتم جلب بيانات كافية للسهم {ticker}")
                continue

            # حساب المؤشرات الفنية - كانت مفقودة قبل كده، وده كان بيخلي
            # كل النصائح ترجع "احتفاظ ومراقبة" دايمًا بسبب fallback على قيم وهمية
            df = calculate_indicators(df)

            if df is None or df.empty:
                print(f"⚠️ تحذير: فشل حساب المؤشرات للسهم {ticker}")
                continue

            latest = df.iloc[-1]
            close_price = float(latest["Close"])

            ema20 = float(latest["EMA_20"]) if "EMA_20" in df.columns and not pd.isna(latest["EMA_20"]) else close_price
            ma200 = float(latest["MA_200"]) if "MA_200" in df.columns and not pd.isna(latest["MA_200"]) else close_price
            rsi = float(latest["RSI_14"]) if "RSI_14" in df.columns and not pd.isna(latest["RSI_14"]) else 50.0
            support = float(latest["Support_20"]) if "Support_20" in df.columns and not pd.isna(latest["Support_20"]) else close_price * 0.95
            resistance = float(latest["Resistance_20"]) if "Resistance_20" in df.columns and not pd.isna(latest["Resistance_20"]) else close_price * 1.05
            atr = float(latest["ATR"]) if "ATR" in df.columns and not pd.isna(latest["ATR"]) else close_price * 0.03

            shares = info["shares"]
            buy_price = info["buy_price"]

            # حساب المكسب أو الخسارة بدقة
            pnl_egp = (close_price - buy_price) * shares
            pnl_pct = ((close_price - buy_price) / buy_price) * 100
            current_value = close_price * shares

            # منطق النصيحة الذكية واستراتيجية الخروج
            structural_stop = support - (0.5 * atr) if support > 0 else close_price - (2 * atr)

            if close_price <= structural_stop or close_price < ma200 * 0.95:
                advice = "بيع فوري / وقف خسارة 🔴"
                reason = "كسر خط الدفاع الرئيسي أو الدعم الهام."
            elif rsi >= 75 or close_price >= resistance * 0.98:
                advice = "جني أرباح جزئي 💰"
                reason = f"تشبع شرائي (RSI: {rsi:.1f}) أو اقتراب من المقاومة."
            elif close_price > ema20 and ema20 > ma200 and rsi <= 70:
                advice = "احتفاظ قوي 🔥"
                reason = "الاتجاه صاعد بقوة والزخم ممتاز."
            else:
                advice = "احتفاظ ومراقبة 🟡"
                reason = "حركة عرضية طبيعية، استمر بالمتابعة."

            portfolio_results.append({
                "ticker": ticker,
                "shares": shares,
                "buy_price": buy_price,
                "price": round(close_price, 2),
                "pnl_egp": round(pnl_egp, 2),
                "pnl_pct": round(pnl_pct, 2),
                "current_value": round(current_value, 2),
                "advice": advice,
                "reason": reason
            })
        except Exception as e:
            print(f"❌ خطأ أثناء تحليل السهم {ticker}: {e}")
            continue

    return portfolio_results
