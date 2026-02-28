# 1. INSTALACIÓN DE LIBRERÍAS
!pip install yfinance pandas matplotlib numpy

import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
# winsound se elimina para evitar error en la nube (Ajuste 1)
import time
import os

# --- CONFIGURACIÓN DE USUARIO ---
print("--- CONFIGURACIÓN INICIAL DEL MONITOR ---")
try:
    balance_cuenta = float(input("💰 Introduce el balance de tu cuenta (USD): "))
    lotaje_operacion = float(input("📈 Introduce el lotaje que usarás (ejemplo: 0.15): "))
except:
    print("⚠️ Entrada no válida. Usando valores por defecto ($5000 balance / 0.10 lotes)")
    balance_cuenta = 5000.0
    lotaje_operacion = 0.10

# --- CONFIGURACIÓN "CARRO COMPLETO" PARA XAUUSD ---
simbolo = "GC=F"        # Futuro del Oro
temporalidad = "30m"
periodo_lookback = 30
umbral_sigma = 2.0

print(f"\n🚀 MONITOR ELITE ACTIVADO (MODO CLOUD)")
print(f"Escaneando {simbolo} | Balance: ${balance_cuenta} | Lote: {lotaje_operacion}")
print(f"Escaneando en 30M cada 60 segundos...")

while True:
    try:
        # --- 1. DESCARGA DE DATOS ---
        df = yf.download(simbolo, period="10d", interval=temporalidad, progress=False)

        # Limpieza de columnas para compatibilidad con la nube (Ajuste 2)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        # --- 2. CÁLCULO DE RENDIMIENTOS LOGARÍTMICOS ---
        df['log_ret'] = np.log(df['Close'] / df['Close'].shift(1))
        df['media'] = df['log_ret'].rolling(window=periodo_lookback).mean()
        df['std'] = df['log_ret'].rolling(window=periodo_lookback).std()

        # Bandas de Desviación
        df['banda_sup'] = df['media'] + (umbral_sigma * df['std'])
        df['banda_inf'] = df['media'] - (umbral_sigma * df['std'])

        # --- 3. IDENTIFICACIÓN DE ANOMALÍAS ---
        df['anomalia'] = np.nan
        df.loc[df['log_ret'] > df['banda_sup'], 'anomalia'] = df['log_ret']
        df.loc[df['log_ret'] < df['banda_inf'], 'anomalia'] = df['log_ret']

        # --- 4. CÁLCULO DEL POC (PRECIO DE DESTINO) ---
        df['vp'] = df['Close'] * df['Volume']
        df['poc'] = df['vp'].rolling(window=periodo_lookback).sum() / df['Volume'].rolling(window=periodo_lookback).sum()

        # --- PIEZA NUEVA: NIVELES INSTITUCIONALES (TP3) ---
        high_recent = df['High'].iloc[-periodo_lookback:].max()
        low_recent = df['Low'].iloc[-periodo_lookback:].min()
        rango = high_recent - low_recent
        tp3_institucional = high_recent + (rango * 0.5) if df['Close'].iloc[-1] > df['media'].iloc[-1] else low_recent - (rango * 0.5)

        # --- 5. REPORTE EN TERMINAL Y ALERTAS ---
        ultimo = df.iloc[-1]
        ahora = time.strftime('%H:%M:%S')

        if not np.isnan(ultimo['anomalia']):
            # CALCULADORA PERSONALIZADA
            puntos_al_poc = abs(ultimo['Close'] - ultimo['poc'])
            ganancia_usd = puntos_al_poc * (lotaje_operacion * 100)
            porcentaje_cuenta = (ganancia_usd / balance_cuenta) * 100

            sl_distancia = rango * 0.20
            sl_sugerido = ultimo['Close'] + sl_distancia if ultimo['log_ret'] > 0 else ultimo['Close'] - sl_distancia
            tipo_accion = "🔴 VENTA MANUAL" if ultimo['log_ret'] > 0 else "🔵 COMPRA MANUAL"

            # --- REPORTE DETALLADO ---
            print("\n" + "!"*50)
            print(f"🔥 ANOMALÍA XAUUSD XGOD DETECTADA 🔥")
            print(f"⏰ Hora: {ahora}")
            print(f"🎯 Acción: {tipo_accion}")
            print(f"💵 Precio Actual: {ultimo['Close']:.2f}")
            print(f"🏁 Target (POC): {ultimo['poc']:.2f}")
            print(f"🛡️ SL Sugerido: {sl_sugerido:.2f}")
            print(f"💰 Ganancia Est: ${ganancia_usd:.2f} USD ({porcentaje_cuenta:.2f}%)")
            print("!"*50)
            print("!"*50 + "\n")

            # --- GENERACIÓN Y APERTURA DE GRÁFICO ---
            fig, ax = plt.subplots(figsize=(10, 5))
            ax.plot(df.index, df['log_ret'], color='gray', alpha=0.7, label='Log Return')
            ax.plot(df.index, df['media'], color='cyan', linestyle='--', label='Media')
            ax.plot(df.index, df['banda_sup'], color='red', linestyle=':', label='Banda +2σ')
            ax.plot(df.index, df['banda_inf'], color='green', linestyle=':', label='Banda -2σ')
            ax.scatter(df.index, df['anomalia'], color='orange', label='ANOMALÍA', s=60, zorder=5)

            ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
            plt.title(f"ALERTA ORO XGOD: {tipo_accion} @ {ultimo['Close']:.2f}")
            plt.legend()
            plt.show()

        else:
            print(f".", end="", flush=True)

        time.sleep(60)

    except Exception as e:
        print(f"\n❌ Error: {e}. Reintentando...")
        time.sleep(10)
