# =====================================
# IMPORTS
# =====================================

import streamlit as st
import pandas as pd
import numpy as np
import ccxt
import ta
import plotly.express as px

from datetime import datetime
from streamlit_autorefresh import st_autorefresh


# =====================================
# CONFIG
# =====================================

st.set_page_config(
    page_title='Scanner Crypto PRO',
    layout='wide'
)

st.title('🚀 Scanner Crypto PRO')
st.caption('Momentum + IA + Multi Timeframe')

# auto refresh cada 15 minutos
st_autorefresh(
    interval=15 * 60 * 1000,
    key="scannerrefresh"
)


# =====================================
# EXCHANGE BYBIT
# =====================================

exchange = ccxt.bybit({
    'enableRateLimit': True,
    'timeout': 30000,
    'options': {
        'defaultType': 'spot'
    }
})


# =====================================
# CONFIGURACIÓN
# =====================================

TIMEFRAMES = ['1h']
TIMEFRAME = '1h'
LIMIT = 100


# =====================================
# CARGAR MONEDAS
# =====================================

markets = exchange.load_markets()

coins_data = []

for symbol, market in markets.items():

    try:

        if (
            market.get('spot')
            and symbol.endswith('/USDT')
            and ':' not in symbol
        ):

            coins_data.append(symbol)

    except:
        continue

COINS = sorted(coins_data)[:10]


# =====================================
# OBTENER DATOS
# =====================================

@st.cache_data(ttl=300)

def obtener_datos(symbol):

    try:

        ohlcv = exchange.fetch_ohlcv(
            symbol,
            timeframe=TIMEFRAME,
            limit=LIMIT
        )

        if not ohlcv:
            return None

        df = pd.DataFrame(
            ohlcv,
            columns=[
                'timestamp',
                'open',
                'high',
                'low',
                'close',
                'volume'
            ]
        )

        return df

    except Exception as e:

        print(f'Error {symbol}: {e}')

        return None


# =====================================
# INDICADORES
# =====================================

def calcular_indicadores(df):

    df['EMA20'] = ta.trend.ema_indicator(
        df['close'],
        window=20
    )

    df['EMA50'] = ta.trend.ema_indicator(
        df['close'],
        window=50
    )

    df['RSI'] = ta.momentum.rsi(
        df['close'],
        window=14
    )

    macd = ta.trend.MACD(df['close'])

    df['MACD'] = macd.macd()

    df['MACD_SIGNAL'] = macd.macd_signal()

    return df


# =====================================
# BREAKOUT
# =====================================

def detectar_breakout(df):

    maximo_reciente = (
        df['high']
        .rolling(20)
        .max()
        .iloc[-2]
    )

    precio_actual = df['close'].iloc[-1]

    return precio_actual > maximo_reciente


# =====================================
# CONSOLIDACIÓN
# =====================================

def detectar_consolidacion(df):

    rango = (
        df['high'].tail(10).max()
        - df['low'].tail(10).min()
    )

    precio = df['close'].iloc[-1]

    porcentaje = rango / precio

    return porcentaje < 0.03


# =====================================
# SCORE
# =====================================

def calcular_score(df):

    last = df.iloc[-1]

    score = 0
    señales = []

    breakout = detectar_breakout(df)

    consolidacion = detectar_consolidacion(df)

    setup_premium = False


    # =====================================
    # EMA
    # =====================================

    if last['close'] > last['EMA20']:

        score += 20
        señales.append('EMA20 Bullish')


    if last['EMA20'] > last['EMA50']:

        score += 20
        señales.append('Tendencia Alcista')


    # =====================================
    # RSI
    # =====================================

    if last['RSI'] > 55:

        score += 15
        señales.append('RSI Bullish')


    elif last['RSI'] < 40:

        score -= 10
        señales.append('RSI Débil')


    # =====================================
    # MACD
    # =====================================

    if last['MACD'] > last['MACD_SIGNAL']:

        score += 20
        señales.append('MACD Bullish')


    # =====================================
    # BREAKOUT
    # =====================================

    if breakout:

        score += 20
        señales.append('BREAKOUT 🚀')


    # =====================================
    # CONSOLIDACIÓN
    # =====================================

    if consolidacion:

        score += 10
        señales.append('Consolidando 👀')


    # =====================================
    # SETUP PREMIUM
    # =====================================

    if breakout and consolidacion:

        score += 15

        señales.append('SETUP PREMIUM 🔥')

        setup_premium = True


    # =====================================
    # MOMENTUM FUERTE
    # =====================================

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


    return score, señales, setup_premium


# =====================================
# HISTORIAL
# =====================================

try:

    historial = pd.read_csv('historial_scanner2.csv')

except:

    historial = pd.DataFrame()


# =====================================
# SCAN
# =====================================

resultados = []

progress = st.progress(0)

for i, coin in enumerate(COINS):

    try:

        total_score = 0
        señales_totales = []
        premium_tf = False

        for tf in TIMEFRAMES:

            TIMEFRAME = tf

            df = obtener_datos(coin)

            if df is None or df.empty:
                continue

            df = calcular_indicadores(df)

            score_tf, señales_tf, premium = calcular_score(df)

            total_score += score_tf

            señales_totales.extend([
                f"[{tf}] {s}" for s in señales_tf
            ])

            if premium:
                premium_tf = True


        final_score = round(
            total_score / len(TIMEFRAMES)
        )

        last = df.iloc[-1]


        # =====================================
        # PERSISTENCIA
        # =====================================

        persistencia = 0

        if not historial.empty:

            historial_coin = historial[
                historial['Coin'] == coin
            ]

            if len(historial_coin) > 0:

                ultimos = historial_coin.tail(3)

                persistencia = len(
                    ultimos[
                        ultimos['Score'] >= 70
                    ]
                )


        # =====================================
        # DELTA
        # =====================================

        delta = 0

        if not historial.empty:

            historial_coin = historial[
                historial['Coin'] == coin
            ]

            if len(historial_coin) > 0:

                ultimo_score = historial_coin.iloc[-1]['Score']

                delta = final_score - ultimo_score


        # =====================================
        # IA BÁSICA
        # =====================================

        ia = 'NEUTRAL'

        consolidacion = detectar_consolidacion(df)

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


        # =====================================
        # ESTADO
        # =====================================

        if final_score >= 85:

            estado = '🔥 EXTREMO'
            color = '🟢'

        elif final_score >= 70:

            estado = '🚀 MUY FUERTE'
            color = '🟡'

        elif final_score >= 50:

            estado = '👀 VIGILAR'
            color = '🟠'

        else:

            estado = '❌ DÉBIL'
            color = '🔴'


        resultados.append({

            'Fecha': datetime.now(),
            'Coin': coin,
            'Precio': round(last['close'], 4),
            'RSI': round(last['RSI'], 2),
            'Score': final_score,
            'Persistencia': persistencia,
            'Delta': delta,
            'Premium': '🔥' if premium_tf else '',
            'IA': ia,
            'Estado': f'{color} {estado}',
            'Señales': ' | '.join(señales_totales[:6])

        })

    except Exception as e:

        print(f'Error {coin}: {e}')

    progress.progress(
        (i + 1) / len(COINS)
    )


# =====================================
# DATAFRAME
# =====================================

resultados_df = pd.DataFrame(resultados)

if resultados_df.empty:

    st.error('No se pudieron obtener datos.')

    st.stop()


# =====================================
# RANKING
# =====================================

resultados_df['Ranking'] = (

    resultados_df['Score']
    + resultados_df['Persistencia'] * 2
    + resultados_df['Delta']

)


# =====================================
# ORDENAR
# =====================================

resultados_df = resultados_df.sort_values(
    by='Ranking',
    ascending=False
)


# =====================================
# GUARDAR HISTORIAL
# =====================================

resultados_df.to_csv(
    'historial_scanner2.csv',
    mode='a',
    index=False,
    header=False,
    encoding='utf-8-sig'
)


# =====================================
# TOP OPORTUNIDADES
# =====================================

st.subheader('🏆 TOP OPORTUNIDADES')

st.dataframe(
    resultados_df,
    use_container_width=True
)


# =====================================
# HEATMAP
# =====================================

fig_heat = px.scatter(

    resultados_df,

    x='RSI',
    y='Score',

    size='Persistencia',

    color='Score',

    hover_name='Coin'

)

st.plotly_chart(
    fig_heat,
    use_container_width=True
)


# =====================================
# WATCHLIST IA
# =====================================

watchlist = resultados_df[

    (resultados_df['Score'] >= 85)
    & (resultados_df['Delta'] > 0)

]

st.subheader('🧠 WATCHLIST IA')

st.dataframe(
    watchlist,
    use_container_width=True
)