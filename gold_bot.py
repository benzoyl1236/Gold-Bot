#!/usr/bin/env python3
"""
Gold Trading Bot with Telegram Notifications
For Pepperstone/OxSecurities VPS Qualification
Author: Trading Bot System
Version: 4.0 - Telegram Edition
"""

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import time
import json
import os
import datetime
import pytz
import sys
import csv
import requests
from typing import Dict, Optional, Tuple, List

# ============================================
# CONFIGURATION
# ============================================

class Config:
    """Bot configuration"""
    
    # Broker Settings
    BROKER = "OXSECURITIES"
    SYMBOL = "XAUUSD.PRO"
    MAGIC_NUMBER = 202502
    
    # Volume Target
    TARGET_VOLUME = 1000000  # $1M notional
    CURRENT_VOLUME = 0
    DAYS_REMAINING = 60
    
    # Telegram Settings
    TELEGRAM_TOKEN = "8269292338:AAHfTtW-9lx05I2yhFIrcdbTCm9p0DTRK6c"  # From @BotFather
    TELEGRAM_CHAT_ID = "1062012157"  # From @userinfobot
    
    # Trading Parameters
    BASE_LOT_SIZE = 0.03
    DEFAULT_SL_PIPS = 25
    DEFAULT_TP_PIPS = 50
    MAX_SPREAD_PIPS = 6.0
    
    # Risk Management
    MAX_RISK_PERCENT = 0.005
    MAX_DAILY_LOSS_PERCENT = 5.0
    MAX_CONSECUTIVE_LOSSES = 5
    MAX_DRAWDOWN_PERCENT = 10.0
    
    # Strategy
    MIN_SETUP_QUALITY = 0.70
    MAX_TRADES_PER_DAY = 8
    CHECK_INTERVAL = 60
    
    # Files
    TRADES_LOG = "trades_log.csv"
    KILL_SWITCH_FILE = "kill_switch.json"
    VOLUME_TRACKER_FILE = "volume_tracker.json"

# ============================================
# TELEGRAM NOTIFICATIONS
# ============================================

class TelegramNotifier:
    """Send notifications to Telegram"""
    
    def __init__(self):
        self.token = Config.TELEGRAM_TOKEN
        self.chat_id = Config.TELEGRAM_CHAT_ID
        self.enabled = bool(self.token and self.chat_id and 
                          self.token != "YOUR_BOT_TOKEN_HERE")
        
        if self.enabled:
            print(f"✅ Telegram notifications ENABLED")
        else:
            print(f"⚠️ Telegram DISABLED - Set token and chat_id in Config")
    
    def send_message(self, text: str) -> bool:
        """Send message to Telegram"""
        if not self.enabled:
            return False
        
        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": "HTML"
        }
        
        try:
            response = requests.post(url, json=payload, timeout=5)
            if response.status_code == 200:
                return True
            else:
                print(f"⚠️ Telegram error: {response.text}")
                return False
        except Exception as e:
            print(f"⚠️ Telegram connection error: {e}")
            return False
    
    def trade_alert(self, direction: str, lots: float, price: float, 
                   sl: float, tp: float, quality: float, notional: float):
        """Send trade alert"""
        emoji = "🟢 BUY" if direction == "BUY" else "🔴 SELL"
        message = f"""
{emoji} <b>TRADE OPENED</b>
━━━━━━━━━━━━━━━
<b>Action:</b> {direction}
<b>Size:</b> {lots:.3f} lots
<b>Price:</b> ${price:.2f}
<b>Stop Loss:</b> ${sl:.2f}
<b>Take Profit:</b> ${tp:.2f}
<b>Quality:</b> {quality:.1f}/1.0
<b>Volume:</b> ${notional:,.0f}
━━━━━━━━━━━━━━━
<i>Gold Trading Bot</i>
"""
        return self.send_message(message)
    
    def trade_closed(self, ticket: int, profit: float, reason: str = ""):
        """Send trade closed alert"""
        emoji = "💰 PROFIT" if profit > 0 else "📉 LOSS"
        message = f"""
{emoji} <b>TRADE CLOSED</b>
━━━━━━━━━━━━━━━
<b>Ticket:</b> #{ticket}
<b>P&L:</b> ${profit:+.2f}
<b>Reason:</b> {reason}
━━━━━━━━━━━━━━━
<i>Gold Trading Bot</i>
"""
        return self.send_message(message)
    
    def volume_update(self, current: float, target: float, percentage: float):
        """Send volume update"""
        bar = "█" * int(percentage/5) + "░" * (20 - int(percentage/5))
        message = f"""
📊 <b>VOLUME UPDATE</b>
━━━━━━━━━━━━━━━
{bar}
<b>Progress:</b> {percentage:.1f}%
<b>Current:</b> ${current:,.0f}
<b>Target:</b> ${target:,.0f}
<b>Remaining:</b> ${target-current:,.0f}
━━━━━━━━━━━━━━━
<i>VPS Qualification Tracker</i>
"""
        return self.send_message(message)
    
    def kill_switch_alert(self, reason: str):
        """Send kill switch alert"""
        message = f"""
🚨 <b>KILL SWITCH ACTIVATED!</b>
━━━━━━━━━━━━━━━
<b>Reason:</b> {reason}
<b>Time:</b> {datetime.datetime.now().strftime('%H:%M:%S')}
━━━━━━━━━━━━━━━
<i>All trading stopped for safety</i>
"""
        return self.send_message(message)
    
    def daily_summary(self, pnl: float, trades: int, volume: float):
        """Send daily summary"""
        message = f"""
📅 <b>DAILY SUMMARY</b>
━━━━━━━━━━━━━━━
<b>Date:</b> {datetime.datetime.now().strftime('%Y-%m-%d')}
<b>P&L:</b> ${pnl:+.2f}
<b>Trades:</b> {trades}
<b>Volume:</b> ${volume:,.0f}
━━━━━━━━━━━━━━━
<i>Gold Trading Bot Report</i>
"""
        return self.send_message(message)
    
    def bot_started(self):
        """Send bot started message"""
        message = f"""
🤖 <b>GOLD TRADING BOT STARTED</b>
━━━━━━━━━━━━━━━
<b>Broker:</b> {Config.BROKER}
<b>Symbol:</b> {Config.SYMBOL}
<b>Time:</b> {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
━━━━━━━━━━━━━━━
<i>Bot is now running</i>
"""
        return self.send_message(message)
    
    def error_alert(self, error: str):
        """Send error alert"""
        message = f"""
⚠️ <b>BOT ERROR</b>
━━━━━━━━━━━━━━━
<b>Error:</b> {error}
<b>Time:</b> {datetime.datetime.now().strftime('%H:%M:%S')}
━━━━━━━━━━━━━━━
<i>Check bot immediately</i>
"""
        return self.send_message(message)

# ============================================
# KILL SWITCH SYSTEM
# ============================================

class KillSwitch:
    """Emergency stop system"""
    
    def __init__(self, telegram: TelegramNotifier):
        self.telegram = telegram
        self.config_file = Config.KILL_SWITCH_FILE
        self.load_state()
        
        self.daily_pnl = 0.0
        self.consecutive_losses = 0
        self.max_daily_loss = 0
        self.max_drawdown = 0
        self.initial_balance = 0
    
    def load_state(self):
        """Load kill switch state"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    self.state = json.load(f)
            except:
                self.state = {"tripped": False, "trip_reason": ""}
        else:
            self.state = {"tripped": False, "trip_reason": ""}
    
    def save_state(self):
        """Save kill switch state"""
        with open(self.config_file, 'w') as f:
            json.dump(self.state, f, indent=2)
    
    def check_kill_switch(self, account_info) -> Tuple[bool, str]:
        """Check if kill switch should trip"""
        if self.state["tripped"]:
            return True, f"Kill switch tripped: {self.state['trip_reason']}"
        
        balance = account_info.balance
        equity = account_info.equity
        
        if self.initial_balance == 0:
            self.initial_balance = balance
        
        drawdown_percent = ((self.initial_balance - equity) / self.initial_balance) * 100
        self.max_drawdown = max(self.max_drawdown, drawdown_percent)
        
        reasons = []
        daily_loss_percent = (self.daily_pnl / balance) * 100 if balance > 0 else 0
        
        if drawdown_percent >= Config.MAX_DRAWDOWN_PERCENT:
            reasons.append(f"Drawdown {drawdown_percent:.1f}%")
        
        if daily_loss_percent <= -Config.MAX_DAILY_LOSS_PERCENT:
            reasons.append(f"Daily loss {abs(daily_loss_percent):.1f}%")
        
        if self.consecutive_losses >= Config.MAX_CONSECUTIVE_LOSSES:
            reasons.append(f"Consecutive losses: {self.consecutive_losses}")
        
        if reasons:
            self.trip_kill_switch(" | ".join(reasons))
            return True, reasons[0]
        
        return False, "OK"
    
    def trip_kill_switch(self, reason: str):
        """Trip the kill switch"""
        self.state["tripped"] = True
        self.state["trip_reason"] = reason
        self.state["trip_time"] = datetime.datetime.now().isoformat()
        self.save_state()
        
        print(f"🔴 KILL SWITCH: {reason}")
        if self.telegram.enabled:
            self.telegram.kill_switch_alert(reason)
        
        self.close_all_positions()
    
    def record_trade_result(self, profit: float):
        """Record trade result"""
        self.daily_pnl += profit
        if profit < 0:
            self.consecutive_losses += 1
        else:
            self.consecutive_losses = 0
    
    def close_all_positions(self):
        """Close all open positions"""
        positions = mt5.positions_get(symbol=Config.SYMBOL)
        if positions:
            print(f"🛑 Closing {len(positions)} positions...")
            for position in positions:
                self.close_position(position)
    
    def close_position(self, position):
        """Close a single position"""
        tick = mt5.symbol_info_tick(Config.SYMBOL)
        if not tick:
            return
        
        order_type = mt5.ORDER_TYPE_SELL if position.type == 0 else mt5.ORDER_TYPE_BUY
        price = tick.ask if order_type == mt5.ORDER_TYPE_SELL else tick.bid
        
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": Config.SYMBOL,
            "volume": position.volume,
            "type": order_type,
            "position": position.ticket,
            "price": price,
            "deviation": 20,
            "magic": Config.MAGIC_NUMBER,
            "comment": "KILL_SWITCH",
            "type_time": mt5.ORDER_TIME_GTC,
        }
        
        result = mt5.order_send(request)
        if result.retcode == mt5.TRADE_RETCODE_DONE:
            print(f"   ✅ Closed #{position.ticket}")
            if self.telegram.enabled:
                self.telegram.trade_closed(position.ticket, position.profit, "Kill Switch")
        else:
            print(f"   ❌ Failed to close #{position.ticket}")

# ============================================
# VOLUME OPTIMIZER
# ============================================

class VolumeOptimizer:
    """Track trading volume"""
    
    def __init__(self, telegram: TelegramNotifier):
        self.telegram = telegram
        self.config_file = Config.VOLUME_TRACKER_FILE
        self.load_state()
        self.calculate_targets()
    
    def load_state(self):
        """Load volume tracking state"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    self.state = json.load(f)
            except:
                self.create_default_state()
        else:
            self.create_default_state()
    
    def create_default_state(self):
        """Create default state"""
        self.state = {
            "current_volume": Config.CURRENT_VOLUME,
            "target_volume": Config.TARGET_VOLUME,
            "start_date": datetime.datetime.now().isoformat(),
            "end_date": (datetime.datetime.now() + 
                        datetime.timedelta(days=Config.DAYS_REMAINING)).isoformat(),
            "trade_history": []
        }
        self.save_state()
    
    def save_state(self):
        """Save volume tracking state"""
        with open(self.config_file, 'w') as f:
            json.dump(self.state, f, indent=2)
    
    def calculate_targets(self):
        """Calculate daily targets"""
        current = self.state["current_volume"]
        target = self.state["target_volume"]
        
        start_date = datetime.datetime.fromisoformat(self.state["start_date"])
        end_date = datetime.datetime.fromisoformat(self.state["end_date"])
        total_days = (end_date - start_date).days
        
        if total_days <= 0:
            total_days = 1
        
        days_elapsed = (datetime.datetime.now() - start_date).days
        self.days_remaining = max(1, total_days - days_elapsed)
        
        total_needed = target - current
        self.daily_target = total_needed / self.days_remaining
        self.current_volume = current
    
    def record_trade(self, lot_size: float, price: float) -> float:
        """Record a trade for volume tracking"""
        notional = lot_size * 100 * price
        old_volume = self.state["current_volume"]
        self.state["current_volume"] += notional
        
        self.state["trade_history"].append({
            "time": datetime.datetime.now().isoformat(),
            "lot_size": lot_size,
            "price": price,
            "notional": notional,
            "cumulative": self.state["current_volume"]
        })
        
        if len(self.state["trade_history"]) > 1000:
            self.state["trade_history"] = self.state["trade_history"][-1000:]
        
        self.save_state()
        self.calculate_targets()
        
        # Check milestones
        old_percentage = (old_volume / Config.TARGET_VOLUME) * 100
        new_percentage = (self.state["current_volume"] / Config.TARGET_VOLUME) * 100
        
        # Send update every 10% milestone
        if int(old_percentage / 10) != int(new_percentage / 10):
            if self.telegram.enabled:
                self.telegram.volume_update(
                    self.state["current_volume"],
                    Config.TARGET_VOLUME,
                    new_percentage
                )
        
        return notional
    
    def show_dashboard(self):
        """Display volume dashboard"""
        current = self.state["current_volume"]
        target = Config.TARGET_VOLUME
        progress = (current / target) * 100 if target > 0 else 0
        
        bar_length = 40
        filled = int(progress * bar_length / 100)
        bar = "█" * filled + "░" * (bar_length - filled)
        
        print("\n" + "="*70)
        print("VOLUME DASHBOARD")
        print("="*70)
        print(f"📊 Progress: {bar} {progress:.1f}%")
        print(f"   Current: ${current:,.0f}")
        print(f"   Target:  ${target:,.0f}")
        print(f"   Remaining: ${target-current:,.0f}")
        
        print(f"\n🎯 Daily Target: ${self.daily_target:,.0f}")
        print(f"   Days remaining: {self.days_remaining}")
        print("="*70)

# ============================================
# TRADING STRATEGY
# ============================================

class GoldTradingStrategy:
    """Gold pullback trading strategy"""
    
    @staticmethod
    def get_market_structure() -> str:
        """Determine market structure"""
        timeframes = [mt5.TIMEFRAME_H4, mt5.TIMEFRAME_H1, mt5.TIMEFRAME_M15]
        bullish = bearish = 0
        
        for tf in timeframes:
            rates = mt5.copy_rates_from_pos(Config.SYMBOL, tf, 0, 50)
            if rates is None:
                continue
            
            df = pd.DataFrame(rates)
            if len(df) >= 10:
                recent = df.tail(10)
                if recent['high'].iloc[-1] > recent['high'].iloc[-5]:
                    bullish += 1
                elif recent['low'].iloc[-1] < recent['low'].iloc[-5]:
                    bearish += 1
        
        if bullish > bearish:
            return "BULLISH"
        elif bearish > bullish:
            return "BEARISH"
        return "NEUTRAL"
    
    @staticmethod
    def find_pullback_setup(structure: str) -> Optional[Dict]:
        """Find pullback setup"""
        if structure == "NEUTRAL":
            return None
        
        for tf in [mt5.TIMEFRAME_H1, mt5.TIMEFRAME_M30, mt5.TIMEFRAME_M15]:
            rates = mt5.copy_rates_from_pos(Config.SYMBOL, tf, 0, 50)
            if rates is None:
                continue
            
            df = pd.DataFrame(rates)
            if len(df) < 20:
                continue
            
            setup = GoldTradingStrategy._analyze_pullback(df, structure, tf)
            if setup:
                setup['timeframe'] = tf
                return setup
        
        return None
    
    @staticmethod
    def _analyze_pullback(df: pd.DataFrame, structure: str, timeframe) -> Optional[Dict]:
        """Analyze pullback pattern"""
        recent = df.tail(10)
        quality = 0.0
        
        if structure == "BULLISH":
            down_candles = sum(1 for i in range(len(recent)-1) 
                             if recent.iloc[i]['close'] < recent.iloc[i]['open'])
            if down_candles >= 3:
                quality += 0.3
                if recent['close'].iloc[-1] > recent['close'].iloc[-3]:
                    quality += 0.3
                if quality >= 0.6:
                    return {
                        'direction': 'BUY',
                        'quality': min(0.95, quality),
                        'entry': recent['close'].iloc[-1]
                    }
        
        elif structure == "BEARISH":
            up_candles = sum(1 for i in range(len(recent)-1) 
                           if recent.iloc[i]['close'] > recent.iloc[i]['open'])
            if up_candles >= 3:
                quality += 0.3
                if recent['close'].iloc[-1] < recent['close'].iloc[-3]:
                    quality += 0.3
                if quality >= 0.6:
                    return {
                        'direction': 'SELL',
                        'quality': min(0.95, quality),
                        'entry': recent['close'].iloc[-1]
                    }
        
        return None

# ============================================
# TRADE EXECUTION
# ============================================

class TradeExecutor:
    """Handle trade execution"""
    
    def __init__(self, kill_switch, volume_optimizer, telegram: TelegramNotifier):
        self.kill_switch = kill_switch
        self.volume_optimizer = volume_optimizer
        self.telegram = telegram
        self.daily_trade_count = 0
        self.last_trade_time = None
    
    def can_trade(self) -> Tuple[bool, str]:
        """Check if we can place a trade"""
        account_info = mt5.account_info()
        if not account_info:
            return False, "No account info"
        
        kill_tripped, reason = self.kill_switch.check_kill_switch(account_info)
        if kill_tripped:
            return False, reason
        
        if self.daily_trade_count >= Config.MAX_TRADES_PER_DAY:
            return False, f"Daily limit: {self.daily_trade_count}"
        
        if self.last_trade_time:
            elapsed = (datetime.datetime.now() - self.last_trade_time).seconds
            if elapsed < 300:
                return False, f"Cooldown: {300-elapsed}s"
        
        spread = self.get_current_spread()
        if spread > Config.MAX_SPREAD_PIPS:
            return False, f"Spread: {spread:.1f}pips"
        
        return True, "OK"
    
    def get_current_spread(self) -> float:
        """Get current spread in pips"""
        symbol_info = mt5.symbol_info(Config.SYMBOL)
        if symbol_info:
            spread_points = symbol_info.ask - symbol_info.bid
            spread_pips = spread_points * 100
            return spread_pips
        return 999.0
    
    def calculate_position_size(self, setup_quality: float) -> float:
        """Calculate position size"""
        account_info = mt5.account_info()
        if not account_info:
            return Config.BASE_LOT_SIZE
        
        risk_amount = account_info.balance * Config.MAX_RISK_PERCENT
        quality_multiplier = 0.5 + (setup_quality * 0.5)
        
        pip_value_per_lot = 10
        base_lot = risk_amount / (Config.DEFAULT_SL_PIPS * pip_value_per_lot)
        adjusted_lot = base_lot * quality_multiplier
        
        adjusted_lot = round(adjusted_lot, 2)
        adjusted_lot = max(0.01, min(adjusted_lot, 0.1))
        
        return adjusted_lot
    
    def execute_trade(self, setup: Dict) -> bool:
        """Execute a trade"""
        can_trade, reason = self.can_trade()
        if not can_trade:
            print(f"❌ Cannot trade: {reason}")
            return False
        
        direction = setup['direction']
        quality = setup['quality']
        lot_size = self.calculate_position_size(quality)
        
        tick = mt5.symbol_info_tick(Config.SYMBOL)
        if not tick:
            print("❌ No tick data")
            return False
        
        if direction == "BUY":
            order_type = mt5.ORDER_TYPE_BUY
            price = tick.ask
            sl_price = price - (Config.DEFAULT_SL_PIPS * 0.1)
            tp_price = price + (Config.DEFAULT_TP_PIPS * 0.1)
        else:
            order_type = mt5.ORDER_TYPE_SELL
            price = tick.bid
            sl_price = price + (Config.DEFAULT_SL_PIPS * 0.1)
            tp_price = price - (Config.DEFAULT_TP_PIPS * 0.1)
        
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": Config.SYMBOL,
            "volume": lot_size,
            "type": order_type,
            "price": price,
            "sl": sl_price,
            "tp": tp_price,
            "deviation": 20,
            "magic": Config.MAGIC_NUMBER,
            "comment": f"GoldBot_{direction}_Q{quality:.2f}",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        
        result = mt5.order_send(request)
        
        if result.retcode == mt5.TRADE_RETCODE_DONE:
            print(f"✅ {direction} {lot_size} lots at ${price:.2f}")
            print(f"   SL: ${sl_price:.2f} TP: ${tp_price:.2f}")
            print(f"   Quality: {quality:.2f}")
            
            self.daily_trade_count += 1
            self.last_trade_time = datetime.datetime.now()
            
            notional = self.volume_optimizer.record_trade(lot_size, price)
            print(f"   Volume: +${notional:,.0f}")
            
            self.log_trade(result, direction, lot_size, quality, sl_price, tp_price, notional)
            
            if self.telegram.enabled:
                self.telegram.trade_alert(direction, lot_size, price, 
                                         sl_price, tp_price, quality, notional)
            
            return True
        else:
            print(f"❌ Trade failed: {result.comment}")
            return False
    
    def log_trade(self, result, direction: str, lot_size: float, 
                 quality: float, sl_price: float, tp_price: float, notional: float):
        """Log trade to CSV"""
        file_exists = os.path.exists(Config.TRADES_LOG)
        
        with open(Config.TRADES_LOG, 'a', newline='') as f:
            writer = csv.writer(f)
            
            if not file_exists:
                writer.writerow([
                    "Timestamp", "Ticket", "Type", "Volume",
                    "Entry", "SL", "TP", "Quality",
                    "Notional", "Comment", "Status"
                ])
            
            writer.writerow([
                datetime.datetime.now().isoformat(),
                result.order,
                direction,
                lot_size,
                result.price,
                sl_price,
                tp_price,
                f"{quality:.2f}",
                f"${notional:,.0f}",
                result.comment,
                "OPEN"
            ])
        
        print(f"📝 Trade logged")

# ============================================
# MAIN BOT
# ============================================

class GoldTradingBot:
    """Main trading bot"""
    
    def __init__(self):
        self.running = False
        self.telegram = TelegramNotifier()
        self.kill_switch = KillSwitch(self.telegram)
        self.volume_optimizer = VolumeOptimizer(self.telegram)
        self.trade_executor = TradeExecutor(self.kill_switch, 
                                          self.volume_optimizer, 
                                          self.telegram)
        self.strategy = GoldTradingStrategy()
        self.last_reset_date = datetime.datetime.now().date()
        
        # Send start notification
        if self.telegram.enabled:
            self.telegram.bot_started()
    
    def initialize(self) -> bool:
        """Initialize MT5 connection"""
        print("="*60)
        print("GOLD TRADING BOT WITH TELEGRAM")
        print("="*60)
        print(f"Start Time: {datetime.datetime.now()}")
        print(f"Broker: {Config.BROKER}")
        print(f"Symbol: {Config.SYMBOL}")
        print(f"Telegram: {'ENABLED' if self.telegram.enabled else 'DISABLED'}")
        print("="*60)
        
        if not mt5.initialize():
            print("❌ Failed to initialize MT5")
            print("Error:", mt5.last_error())
            return False
        
        symbol_info = mt5.symbol_info(Config.SYMBOL)
        if not symbol_info:
            print(f"❌ Symbol {Config.SYMBOL} not found")
            mt5.shutdown()
            return False
        
        if not symbol_info.visible:
            mt5.symbol_select(Config.SYMBOL, True)
        
        print("✅ MT5 initialized successfully")
        self.volume_optimizer.show_dashboard()
        
        return True
    
    def run(self):
        """Main trading loop"""
        if not self.initialize():
            return
        
        self.running = True
        print("\n🚀 Bot started. Press Ctrl+C to stop.\n")
        
        try:
            while self.running:
                self.daily_reset()
                
                if not self.should_trade_now():
                    time.sleep(Config.CHECK_INTERVAL)
                    continue
                
                structure = self.strategy.get_market_structure()
                setup = self.strategy.find_pullback_setup(structure)
                
                if setup:
                    print(f"\n📡 Setup: {setup['direction']} (Quality: {setup['quality']:.2f})")
                    
                    if setup['quality'] >= Config.MIN_SETUP_QUALITY:
                        self.trade_executor.execute_trade(setup)
                    else:
                        print(f"   ❌ Quality {setup['quality']:.2f} < {Config.MIN_SETUP_QUALITY}")
                
                self.show_periodic_dashboard()
                time.sleep(Config.CHECK_INTERVAL)
                
        except KeyboardInterrupt:
            print("\n\n🛑 Bot stopped by user")
        except Exception as e:
            print(f"\n❌ Error: {e}")
            if self.telegram.enabled:
                self.telegram.error_alert(str(e))
            import traceback
            traceback.print_exc()
        finally:
            self.shutdown()
    
    def should_trade_now(self) -> bool:
        """Check if current time is good for trading"""
        now = datetime.datetime.now(pytz.utc)
        hour = now.hour
        
        # Trade during London/NY overlap (13-16 GMT)
        return 13 <= hour <= 21
    
    def daily_reset(self):
        """Reset daily counters"""
        today = datetime.datetime.now().date()
        
        if today != self.last_reset_date:
            print(f"\n📅 New day: {today}")
            self.trade_executor.daily_trade_count = 0
            self.kill_switch.daily_pnl = 0
            self.last_reset_date = today
            
            self.volume_optimizer.show_dashboard()
    
    def show_periodic_dashboard(self):
        """Show dashboard periodically"""
        now = datetime.datetime.now()
        
        if now.minute == 0:  # Every hour
            self.volume_optimizer.show_dashboard()
            
            account_info = mt5.account_info()
            if account_info:
                print(f"\n💰 Account: ${account_info.equity:.2f} "
                      f"(PnL: ${account_info.equity - account_info.balance:+.2f})")
    
    def shutdown(self):
        """Clean shutdown"""
        print("\n🔒 Shutting down bot...")
        
        if self.kill_switch.state["tripped"]:
            print("Kill switch tripped - positions closed")
        else:
            print("No kill switch - positions remain open")
        
        mt5.shutdown()
        print("✅ Bot shutdown complete")

# ============================================
# SETUP SCRIPT
# ============================================

def setup_telegram():
    """Setup Telegram credentials"""
    print("="*60)
    print("TELEGRAM SETUP INSTRUCTIONS")
    print("="*60)
    print("1. Open Telegram, search for @BotFather")
    print("2. Send '/newbot' and follow instructions")
    print("3. Get your bot token (looks like: 1234567890:ABCdefGHIjkl...")
    print("4. Search for @userinfobot to get your Chat ID")
    print("5. Update TELEGRAM_TOKEN and TELEGRAM_CHAT_ID in Config")
    print("="*60)
    
    token = input("Enter your bot token (or press Enter to skip): ").strip()
    chat_id = input("Enter your chat ID (or press Enter to skip): ").strip()
    
    if token and chat_id:
        # Update the config file
        with open(__file__, 'r') as f:
            content = f.read()
        
        content = content.replace('TELEGRAM_TOKEN = "YOUR_BOT_TOKEN_HERE"', 
                                 f'TELEGRAM_TOKEN = "{token}"')
        content = content.replace('TELEGRAM_CHAT_ID = "YOUR_CHAT_ID_HERE"', 
                                 f'TELEGRAM_CHAT_ID = "{chat_id}"')
        
        with open(__file__, 'w') as f:
            f.write(content)
        
        print("✅ Telegram credentials updated!")
        print("Restart the bot to enable notifications.")
    else:
        print("⚠️  Telegram setup skipped. Bot will run without notifications.")

# ============================================
# MAIN EXECUTION
# ============================================

if __name__ == "__main__":
    # Check if first run
    if Config.TELEGRAM_TOKEN == "8269292338:AAHfTtW-9lx05I2yhFIrcdbTCm9p0DTRK6c":
        print("First time setup detected!")
        setup_choice = input("Setup Telegram notifications? (y/n): ").lower()
        if setup_choice == 'y':
            setup_telegram()
    
    # Run the bot
    bot = GoldTradingBot()
    bot.run()