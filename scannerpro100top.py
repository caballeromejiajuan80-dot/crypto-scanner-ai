import streamlit as st
import pandas as pd
import plotly.express as px
import ccxt
from ta.momentum import RSIIndicator
from ta.trend import EMAIndicator, MACD
import plotly.express as px
import time
from datetime import datetime
import os


# =====================================
# CONFIG
# =====================================

TIMEFRAME = '1h'
LIMIT = 120

TIMEFRAMES = ['15m', '1h', '4h']

exchange = ccxt.binance({
    'enableRateLimit': True
})


markets = exchange.load_markets()
tickers = exchange.fetch_tickers()

coins_data = []

for symbol, market in markets.items():

    if (
        symbol.endswith('/USDT')
        and ':' not in symbol
        and market['spot']
    ):

        volume = tickers[symbol].get('quoteVolume', 0)

        # FILTRO DE VOLUMEN
        if volume < 5000000:
            continue

        coins_data.append((symbol, volume))

coins_data = sorted(
    coins_data,
    key=lambda x: x[1],
    reverse=True
)

COINS = [coin[0] for coin in coins_data[:50]]

# =====================================
# EXCLUIR STABLECOINS
# =====================================

EXCLUIR = [
    'USDC/USDT',
    'FDUSD/USDT',
    'TUSD/USDT',
    'USDP/USDT',
    'DAI/USDT',
    'RLUSD/USDT',
    'BUSD/USDT',
    'U/USDT',
    'USD1/USDT',
    'EUR/USDT',
    
]   

COINS = [
    coin for coin in COINS
    if coin not in EXCLUIR
]


# =====================================
# PERSISTENCIA SCORE
# =====================================

if 'score_history' not in st.session_state:
    st.session_state.score_history = {}



# =====================================
# FUNCIONES
# =====================================

def obtener_datos(symbol):
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe=TIMEFRAME, limit=LIMIT)

    df = pd.DataFrame(
        ohlcv,
        columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
    )

    return df


def calcular_indicadores(df):

    # RSI
    rsi = RSIIndicator(close=df['close'], window=14)
    df['RSI'] = rsi.rsi()

    # EMA20
    ema20 = EMAIndicator(close=df['close'], window=20)
    df['EMA20'] = ema20.ema_indicator()

    # EMA50
    ema50 = EMAIndicator(close=df['close'], window=50)
    df['EMA50'] = ema50.ema_indicator()

    # MACD
    macd = MACD(close=df['close'])
    df['MACD'] = macd.macd()
    df['MACD_SIGNAL'] = macd.macd_signal()

    # Volumen promedio
    df['VOL_AVG'] = df['volume'].rolling(20).mean()

    return df


def calcular_score(df):

    last = df.iloc[-1]

    score = 0
    señales = []

    setup_premium = False

    # =====================================
    # BREAKOUT Y CONSOLIDACIÓN
    # =====================================

    breakout = detectar_breakout(df)

    consolidacion = detectar_consolidacion(df)


    # =====================================
    # ACUMULACIÓN TEMPRANA
    # =====================================

    if (
        consolidacion
        and last['RSI'] > 45
        and last['RSI'] < 60
        and last['close'] > last['EMA20'] * 0.98
    ):

        score += 15

        señales.append('Acumulación Inteligente 🧠')


    # =====================================
    # VOLUMEN CRECIENTE
    # =====================================

    volumen_prev = df['volume'].iloc[-2]

    if (
        last['volume'] > volumen_prev
        and last['volume'] > last['VOL_AVG']
    ):

        score += 10

        señales.append('Volumen Creciendo 📈')



    # =====================================
    # RSI
    # =====================================

    if last['RSI'] > 55 and last['RSI'] < 70:

        score += 8

        señales.append('RSI Bullish')


    elif last['RSI'] >= 70 and last['RSI'] < 80:

        score += 5

        señales.append('RSI Alto')


    elif last['RSI'] >= 80:

        score -= 20

        señales.append('Sobrecomprada ⚠️')


    elif last['RSI'] < 40:

        score -= 10

        señales.append('RSI Débil')

    # =====================================
    # EMA20
    # =====================================

    if last['close'] > last['EMA20']:
        score += 15
        señales.append('Sobre EMA20')

    # =====================================
    # EMA50
    # =====================================

    if last['close'] > last['EMA50']:
        score += 10
        señales.append('Sobre EMA50')

    # =====================================
    # TENDENCIA
    # =====================================

    if last['EMA20'] > last['EMA50']:

        score += 15

        señales.append('Tendencia Alcista 📈')

    else:

        score -= 10

        señales.append('Tendencia Débil')

    # =====================================
    # MACD
    # =====================================

    if last['MACD'] > last['MACD_SIGNAL']:
        score += 20
        señales.append('MACD Bullish')

    else:
        score -= 5

    # =====================================
    # VOLUMEN
    # =====================================

    if last['volume'] > last['VOL_AVG'] * 2:
        score += 25
        señales.append('Explosión de Volumen')

    elif last['volume'] > last['VOL_AVG'] * 1.5:
        score += 15
        señales.append('Volumen Alto')

    # =====================================
    # TENDENCIA
    # =====================================

    if last['EMA20'] > last['EMA50']:
        score += 15
        señales.append('Tendencia Alcista')

    # =====================================
    # CLASIFICACIÓN
    # =====================================

    if score >= 80:
        estado = '🔥 MUY FUERTE'

    elif score >= 60:
        estado = '🚀 FUERTE'

    elif score >= 40:
        estado = '👀 VIGILAR'

    else:
        estado = '❌ DÉBIL'


    # =====================================
    # COMBINACIONES PODEROSAS
    # =====================================

    if breakout and consolidacion:

        score += 15
        señales.append('SETUP FUERTE 🚀')

        setup_premium = True

    if (
        last['MACD'] > last['MACD_SIGNAL']
        and last['close'] > last['EMA20']
        and last['RSI'] > 55
    ):

        score += 10
        señales.append('Momentum Confirmado 🔥')    


    # =====================================
    # SETUPS PREMIUM
    # =====================================

    setup_premium = False

    # breakout + consolidación
    if breakout and consolidacion:

        score += 15

        señales.append('SETUP PREMIUM 🚀')

        setup_premium = True


    # momentum muy alineado
    if (
        last['MACD'] > last['MACD_SIGNAL']
        and last['close'] > last['EMA20']
        and last['EMA20'] > last['EMA50']
        and last['RSI'] > 60
    ):

        score += 15

        señales.append('Momentum Explosivo 🔥')

        setup_premium = True


    # =====================================
    # AGOTAMIENTO
    # =====================================

    if last['RSI'] > 80:

        score -= 20

        señales.append('Sobrecomprada ⚠️')


    elif last['RSI'] > 75:

        score -= 10

        señales.append('RSI Muy Alto')

    return score, estado, señales, setup_premium


# =====================================
# BREAKOUT DETECTOR
# =====================================

def detectar_breakout(df):

    maximo_reciente = df['high'].rolling(20).max().iloc[-2]
    precio_actual = df['close'].iloc[-1]

    if precio_actual > maximo_reciente:
        return True

    return False

# =====================================
# CONSOLIDACIÓN
# =====================================

def detectar_consolidacion(df):

    # rango últimas velas
    maximo = df['high'].iloc[-10:].max()

    minimo = df['low'].iloc[-10:].min()

    precio_actual = df['close'].iloc[-1]

    rango_pct = (
        (maximo - minimo) / precio_actual
    ) * 100

    # volumen
    volumen_actual = df['volume'].iloc[-1]

    volumen_promedio = (
        df['volume'].rolling(20).mean().iloc[-1]
    )

    # RSI
    rsi = df['RSI'].iloc[-1]

    # condiciones
    if (
        rango_pct < 5
        and volumen_actual < volumen_promedio
        and 45 < rsi < 65
    ):

        return True

    return False




# =====================================
# MULTI TIMEFRAME
# =====================================

def analizar_timeframe(symbol, timeframe):

    ohlcv = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=LIMIT)

    df = pd.DataFrame(
        ohlcv,
        columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
    )

    df = calcular_indicadores(df)

    score, estado, señales, setup_premium = calcular_score(df)

    breakout = detectar_breakout(df)

    consolidacion = detectar_consolidacion(df)

    if (
        breakout
        and last['volume'] > last['VOL_AVG'] * 1.5
        and last['close'] > last['EMA20']
    ):

        score += 25

        señales.append('BREAKOUT REAL 🚀')

    elif breakout:

        score += 5

        señales.append('Breakout Débil')

    return score, señales, setup_premium

    # =====================================
    # CONSOLIDACIÓN
    # =====================================

    if consolidacion:
        score += 10
        señales.append('Consolidando 👀')

    score, estado, señales, setup_premium = calcular_score(df)




# =====================================
# STREAMLIT
# =====================================

st.set_page_config(
    page_title='Scanner Crypto PRO',
    layout='wide'
)

st.title('🚀 Scanner Crypto PRO')
st.caption('Momentum + Score Automático')

# =====================================
# HISTORIAL
# =====================================

try:

    historial_df = pd.read_csv(
        'historial_scanner2.csv'
    )

except:
    historial_df = pd.DataFrame()


# =====================================
# SCAN
# =====================================

resultados = []

progress = st.progress(0)

for i, coin in enumerate(COINS):

    try:

        total_score = 0
        señales_totales = []

        for tf in TIMEFRAMES:

            score_tf, señales_tf, premium_tf = analizar_timeframe(coin, tf)

            total_score += score_tf

            señales_totales.extend([
                f"[{tf}] {s}" for s in señales_tf
            ])

        final_score = round(total_score / len(TIMEFRAMES))

        ia = 'NEUTRAL'

        df = obtener_datos(coin)
        df = calcular_indicadores(df)

        last = df.iloc[-1]

        consolidacion = detectar_consolidacion(df)

        # =====================================
        # IA BÁSICA
        # =====================================

        if (
            final_score >= 85
            and persistencia >= 3
            and delta > 5
            and premium_tf
        ):

            ia = '🚀 ALTA PROBABILIDAD'


        elif (
            last['RSI'] > 80
            and delta < 0
        ):

            ia = '⚠️ POSIBLE AGOTAMIENTO'


        elif (
            consolidacion
            and delta > 0
        ):

            ia = '👀 POSIBLE ACUMULACIÓN'

        if final_score >= 85:
            estado = '🔥 EXTREMO'

        elif final_score >= 70:
            estado = '🚀 MUY FUERTE'

        elif final_score >= 50:
            estado = '👀 VIGILAR'

        else:
            estado = '❌ DÉBIL'

        if final_score >= 85:
            color = "🟢"

        elif final_score >= 60:
            color = "🟡"

        else:
            color = "🔴"


        # =====================================
        # ALERTAS
        # =====================================

        if final_score >= 90:

            st.warning(
                f'🔥 ALERTA EXTREMA: {coin}'
         )

        if 'BREAKOUT 🚀' in señales_totales:

            st.info(
                f'🚀 POSIBLE BREAKOUT: {coin}'
            )

        if 'Consolidando 👀' in señales_totales:

            st.success(
                f'👀 CONSOLIDANDO: {coin}'
            )





        # =====================================
        # GUARDAR SCORE HISTÓRICO
        # =====================================

        if coin not in st.session_state.score_history:
            st.session_state.score_history[coin] = []

        st.session_state.score_history[coin].append(final_score)

        # mantener últimos 10 scores
        st.session_state.score_history[coin] = (
            st.session_state.score_history[coin][-10:]
        )

        # =====================================
        # PERSISTENCIA
        # =====================================

        scores = st.session_state.score_history[coin]

        persistencia = 0

        for s in scores:
            if s >= 70:
                persistencia += 1
        
        # =====================================
        # DELTA SCORE
        # =====================================

        delta = 0

        if len(scores) >= 2:
            delta = scores[-1] - scores[-2]


        resultados.append({
            'Fecha': datetime.now(),
            'Coin': coin,
            'Precio': round(last['close'], 4),
            'RSI': round(last['RSI'], 2),
            'Score': final_score,
            'Persistencia': persistencia,
            'Delta': delta,
            'Premium': '🔥' if premium_tf else '',
            'Estado': f'{color} {estado}',
            'Señales': ' | '.join(señales_totales[:6])
      })

    except Exception as e:
        st.error(f'Error con {coin}: {e}')


# =====================================
# TABLA
# =====================================

resultados_df = pd.DataFrame(resultados)


if len(resultados) == 0:
    st.error("No se pudieron obtener datos.")
    st.stop()

# =====================================
# GUARDAR HISTORIAL
# =====================================

resultados_df.to_csv(
    'historial_scanner2.csv',
    mode='a',
    index=False,
    header=not os.path.exists('historial_scanner2.csv'),
    encoding='utf-8-sig'
)


resultados_df = resultados_df.sort_values(
    by='Score',
    ascending=False
)

st.subheader('🏆 TOP OPORTUNIDADES')

st.dataframe(
    resultados_df,
    use_container_width=True
)

# =====================================
# DASHBOARD HISTÓRICO
# =====================================

st.subheader('📈 Dashboard Histórico')

if not historial_df.empty:

    coin_select = st.selectbox(
        'Selecciona Coin',
        historial_df['Coin'].unique()
    )

    coin_df = historial_df[
        historial_df['Coin'] == coin_select
    ]

    # =====================================
    # SCORE HISTÓRICO
    # =====================================

    fig_score = px.line(
        coin_df,
        x='Fecha',
        y='Score',
        title=f'Score Histórico - {coin_select}'
    )

    st.plotly_chart(
        fig_score,
        use_container_width=True
    )



# =====================================
# TOP 5
# =====================================

st.subheader('📈 TOP 5 SCORE')

fig = px.bar(
    resultados_df.head(5),
    x='Coin',
    y='Score',
    text='Score'
)

st.plotly_chart(fig, use_container_width=True)

# =====================================
# ALERTAS
# =====================================

st.subheader('🚨 ALERTAS')

for _, row in resultados_df.iterrows():

    if row['Score'] >= 80:
        st.success(
            f"{row['Coin']} | SCORE: {row['Score']} | {row['Estado']}"
        )

    elif row['Score'] >= 60:
        st.warning(
            f"{row['Coin']} | SCORE: {row['Score']} | {row['Estado']}"
        )



# =====================================
# AUTO REFRESH
# =====================================

st.caption('Actualización automática cada vez que recargas')


