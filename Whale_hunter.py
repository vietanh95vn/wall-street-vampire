

import telebot
from playwright.sync_api import sync_playwright
import sqlite3
import time
import random
def trigger(message):
    try:
        with sync_playwright() as p:
            browers = p.chromium.launch(headless=True)
            page = browers.new_page()
            url = f"https://finance.yahoo.com/quote/{message}/"
            page.goto(url, wait_until="domcontentloaded", timeout= 30000)
            price_anchor = page.locator('[data-testid="qsp-price"]').nth(0)
            price_anchor.wait_for(state="visible",timeout=30000)
            volume_anchor = page.locator('fin-streamer[data-field="regularMarketVolume"]').nth(0)
            raw_price = price_anchor.inner_text()
            raw_volume = volume_anchor.inner_text()
            #clean data
            clean_price = float(raw_price.replace(",",""))
            clean_volume = int(raw_volume.replace(",",""))
            cash_flow = clean_price * clean_volume
            browers.close()
            
        conn = sqlite3.connect("Data_Financial.db")
        cursor = conn.cursor()
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS price_stock(
                           symbol_stock TEXT,
                           real_price REAL,
                           volume INTEGER,
                           cash_flow REAL
                       )
                       ''')
        cursor.execute('''
                       INSERT INTO price_stock(symbol_stock , real_price , volume , cash_flow)
                       VALUES(?,?,?,?)
                       ''',(message,clean_price,clean_volume,cash_flow))
        conn.commit()
        conn.close()
        return f"Result {message}\n Price:{clean_price}\n Volume Trade :{clean_volume}\n Total cash flow {cash_flow}"
    except Exception as e:
        return f" Playwright tank have some trouble {e}"
TOKEN = "" # Your Token  
bot = telebot.TeleBot(TOKEN)
print("Starting Telegram Radar.....")
@bot.message_handler(commands=["start"])
def welcome(message):
    bot.reply_to(message,"Roger!")
@bot.message_handler(commands=["scan"])
def scan(message):
    context_message = message.text.split()
    if len(context_message) > 1 :
        symbol_stock = context_message[1:]
        bot.reply_to(message , f"Received the order {symbol_stock},Playwright is getting ready to stole ")
        for symbol in symbol_stock:
            clean_symbol = symbol.upper()
            result_stock = trigger(clean_symbol)
            bot.reply_to(message,result_stock)
            time.sleep(random.uniform(1,3))
        
    else:
        bot.reply_to(message,"Wrong Word , need type correct as /scan AAPL")
        
print("Radar is scanning 24/7......")
        
@bot.message_handler(commands=["report"]) 
def get_database_report(message):
    try:
        bot.reply_to(message, "🔍 Accessing Database... Please wait!")
        conn = sqlite3.connect("Data_Financial.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM price_stock")
        all_recorded = cursor.fetchall()
        conn.close()
        if len(all_recorded) == 0 :
            bot.reply_to(message , "DataBase is empty , Boss")
            return
        final_report = "📊 **WALL STREET DATABASE REPORT** 📊\n\n"
        for row in all_recorded:
            stock_symbol = row[0]
            real_price = row[1]
            volume_trade = row[2]
            cash_flow = row[3]
            final_report += f"Symbol : {stock_symbol}\n"
            final_report += f"Price $ :{real_price}\n"
            final_report += f"Volume Trade : {volume_trade}\n"
            final_report += f"Cash Flow :{cash_flow}\n"
            final_report += "--------------------------\n"
        bot.reply_to(message, final_report)
            
    except Exception as error:
        bot.reply_to(message , f"DataBase error: {error}")
bot.infinity_polling()
    
    