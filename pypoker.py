#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PyPoker Pro - 专业扑克牌游戏
包含21点、德州扑克、炸金花三种经典玩法
支持多难度AI对战，精美界面和流畅动画

运行前请确保已安装pygame: pip install pygame
"""

import pygame
import random
import math
import time
from enum import Enum
from dataclasses import dataclass
from typing import List, Optional, Tuple
import sys

# ==================== 初始化 Pygame ====================
pygame.init()
pygame.mixer.init()

# ==================== 常量定义 ====================
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 800
FPS = 60

# 颜色定义
COLORS = {
    'background': (15, 45, 30),
    'table_green': (34, 85, 51),
    'table_border': (139, 90, 43),
    'gold': (255, 215, 0),
    'white': (255, 255, 255),
    'black': (0, 0, 0),
    'red': (220, 53, 69),
    'blue': (0, 123, 255),
    'gray': (128, 128, 128),
    'dark_gray': (64, 64, 64),
    'light_gray': (200, 200, 200),
    'card_back': (70, 130, 180),
    'button': (46, 139, 87),
    'button_hover': (60, 179, 113),
    'button_disabled': (100, 100, 100),
    'shadow': (0, 0, 0, 100),
    'hearts': (220, 20, 60),
    'diamonds': (220, 20, 60),
    'clubs': (30, 30, 30),
    'spades': (30, 30, 30),
}

# 卡牌尺寸
CARD_WIDTH = 80
CARD_HEIGHT = 120

# 花色符号
SUIT_SYMBOLS = {'hearts': '♥', 'diamonds': '♦', 'clubs': '♣', 'spades': '♠'}
SUIT_NAMES = {'hearts': '红桃', 'diamonds': '方块', 'clubs': '梅花', 'spades': '黑桃'}
RANK_NAMES = {1: 'A', 2: '2', 3: '3', 4: '4', 5: '5', 6: '6', 7: '7', 
              8: '8', 9: '9', 10: '10', 11: 'J', 12: 'Q', 13: 'K', 14: '小王', 15: '大王'}


# ==================== 数据类 ====================
@dataclass
class Card:
    """扑克牌类"""
    suit: str  # hearts, diamonds, clubs, spades
    rank: int  # 1-13 (A=1, J=11, Q=12, K=13)
    face_up: bool = True
    x: float = 0
    y: float = 0
    target_x: float = 0
    target_y: float = 0
    angle: float = 0
    scale: float = 1.0
    
    def get_display_rank(self) -> str:
        return RANK_NAMES[self.rank]
    
    def get_suit_symbol(self) -> str:
        return SUIT_SYMBOLS[self.suit]
    
    def get_blackjack_value(self) -> List[int]:
        """21点中的牌值"""
        if self.rank == 1:
            return [1, 11]
        elif self.rank >= 10:
            return [10]
        return [self.rank]
    
    def update_position(self, speed: float = 0.15):
        """平滑移动动画"""
        self.x += (self.target_x - self.x) * speed
        self.y += (self.target_y - self.y) * speed


class Deck:
    """牌组类"""
    def __init__(self, num_decks: int = 1):
        self.cards: List[Card] = []
        self.num_decks = num_decks
        self.reset()
    
    def reset(self):
        self.cards = []
        suits = ['hearts', 'diamonds', 'clubs', 'spades']
        for _ in range(self.num_decks):
            for suit in suits:
                for rank in range(1, 14):
                    self.cards.append(Card(suit=suit, rank=rank))
        self.shuffle()
    
    def shuffle(self):
        random.shuffle(self.cards)
    
    def deal(self, face_up: bool = True) -> Optional[Card]:
        if self.cards:
            card = self.cards.pop()
            card.face_up = face_up
            return card
        return None
    
    def cards_remaining(self) -> int:
        return len(self.cards)


class Player:
    """玩家类"""
    def __init__(self, name: str, chips: int = 1000, is_ai: bool = False, ai_level: int = 1):
        self.name = name
        self.chips = chips
        self.hand: List[Card] = []
        self.bet = 0
        self.is_ai = is_ai
        self.ai_level = ai_level  # 1=简单, 2=中等, 3=困难
        self.is_standing = False
        self.is_busted = False
        self.is_folded = False
        self.is_all_in = False
        self.current_bet = 0  # 当前轮下注
    
    def clear_hand(self):
        self.hand = []
        self.bet = 0
        self.is_standing = False
        self.is_busted = False
        self.is_folded = False
        self.is_all_in = False
        self.current_bet = 0
    
    def add_card(self, card: Card):
        self.hand.append(card)
    
    def get_blackjack_total(self) -> int:
        """计算21点总点数"""
        total = 0
        aces = 0
        for card in self.hand:
            if not card.face_up:
                continue
            if card.rank == 1:
                aces += 1
                total += 11
            elif card.rank >= 10:
                total += 10
            else:
                total += card.rank
        
        while total > 21 and aces > 0:
            total -= 10
            aces -= 1
        
        return total
    
    def get_true_blackjack_total(self) -> int:
        """计算21点真实总点数（包括暗牌）"""
        total = 0
        aces = 0
        for card in self.hand:
            if card.rank == 1:
                aces += 1
                total += 11
            elif card.rank >= 10:
                total += 10
            else:
                total += card.rank
        
        while total > 21 and aces > 0:
            total -= 10
            aces -= 1
        
        return total


# ==================== 游戏状态枚举 ====================
class GameState(Enum):
    MAIN_MENU = 1
    GAME_SELECT = 2
    SETTINGS = 3
    RULES = 4
    BLACKJACK = 5
    TEXAS_HOLDEM = 6
    THREE_CARD = 7
    LANDLORD = 8
    GAME_OVER = 9


class BlackjackState(Enum):
    BETTING = 1
    DEALING = 2
    PLAYER_TURN = 3
    DEALER_TURN = 4
    RESULT = 5


class TexasState(Enum):
    BETTING = 1
    PRE_FLOP = 2
    FLOP = 3
    TURN = 4
    RIVER = 5
    SHOWDOWN = 6
    RESULT = 7


class ThreeCardState(Enum):
    BETTING = 1
    DEALING = 2
    SHOWDOWN = 3
    RESULT = 4


class LandlordState(Enum):
    DEALING = 1
    BIDDING = 2
    PLAYING = 3
    RESULT = 4


# ==================== UI 组件 ====================
class Button:
    """按钮类"""
    def __init__(self, x: int, y: int, width: int, height: int, text: str,
                 color=None, hover_color=None, text_color=None, font_size: int = 24):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color or COLORS['button']
        self.hover_color = hover_color or COLORS['button_hover']
        self.text_color = text_color or COLORS['white']
        self.font_size = font_size
        self.is_hovered = False
        self.is_enabled = True
        self.scale = 1.0
        self.target_scale = 1.0
    
    def update(self, mouse_pos):
        self.is_hovered = self.rect.collidepoint(mouse_pos) and self.is_enabled
        self.target_scale = 1.05 if self.is_hovered else 1.0
        self.scale += (self.target_scale - self.scale) * 0.2
    
    def draw(self, screen, font):
        # 计算缩放后的矩形
        scaled_width = int(self.rect.width * self.scale)
        scaled_height = int(self.rect.height * self.scale)
        scaled_x = self.rect.centerx - scaled_width // 2
        scaled_y = self.rect.centery - scaled_height // 2
        scaled_rect = pygame.Rect(scaled_x, scaled_y, scaled_width, scaled_height)
        
        # 绘制阴影
        shadow_rect = scaled_rect.copy()
        shadow_rect.x += 4
        shadow_rect.y += 4
        pygame.draw.rect(screen, COLORS['dark_gray'], shadow_rect, border_radius=10)
        
        # 绘制按钮
        color = COLORS['button_disabled'] if not self.is_enabled else (
            self.hover_color if self.is_hovered else self.color)
        pygame.draw.rect(screen, color, scaled_rect, border_radius=10)
        pygame.draw.rect(screen, COLORS['gold'], scaled_rect, 2, border_radius=10)
        
        # 绘制文字
        text_font = pygame.font.Font(None, int(self.font_size * self.scale))
        try:
            text_font = pygame.font.SysFont('simhei', int(self.font_size * self.scale))
        except:
            pass
        text_surface = text_font.render(self.text, True, self.text_color)
        text_rect = text_surface.get_rect(center=scaled_rect.center)
        screen.blit(text_surface, text_rect)
    
    def is_clicked(self, event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self.rect.collidepoint(event.pos) and self.is_enabled
        return False


class ChipSelector:
    """筹码选择器"""
    def __init__(self, x: int, y: int):
        self.x = x
        self.y = y
        self.chips = [10, 25, 50, 100, 500]
        self.selected_bet = 0
        self.chip_rects = []
        self.create_chip_rects()
    
    def create_chip_rects(self):
        self.chip_rects = []
        for i, chip in enumerate(self.chips):
            rect = pygame.Rect(self.x + i * 70, self.y, 60, 60)
            self.chip_rects.append(rect)
    
    def draw(self, screen, font, max_bet: int):
        chip_colors = {
            10: (255, 255, 255),
            25: (0, 128, 0),
            50: (0, 0, 255),
            100: (0, 0, 0),
            500: (128, 0, 128)
        }
        
        for i, (chip, rect) in enumerate(zip(self.chips, self.chip_rects)):
            color = chip_colors.get(chip, (128, 128, 128))
            enabled = chip <= max_bet
            
            # 绘制筹码
            if enabled:
                pygame.draw.circle(screen, color, rect.center, 28)
                pygame.draw.circle(screen, COLORS['gold'], rect.center, 28, 3)
                pygame.draw.circle(screen, COLORS['white'], rect.center, 20, 2)
            else:
                pygame.draw.circle(screen, COLORS['gray'], rect.center, 28)
            
            # 绘制数值
            text_color = COLORS['black'] if chip == 10 else COLORS['white']
            if not enabled:
                text_color = COLORS['dark_gray']
            chip_font = pygame.font.Font(None, 20)
            text = chip_font.render(str(chip), True, text_color)
            text_rect = text.get_rect(center=rect.center)
            screen.blit(text, text_rect)
        
        # 显示已选择的下注额
        try:
            bet_font = pygame.font.SysFont('simhei', 28)
        except:
            bet_font = pygame.font.Font(None, 28)
        bet_text = bet_font.render(f"下注: ${self.selected_bet}", True, COLORS['gold'])
        screen.blit(bet_text, (self.x, self.y - 40))
    
    def handle_click(self, pos, max_bet: int) -> bool:
        for i, rect in enumerate(self.chip_rects):
            if rect.collidepoint(pos):
                chip_value = self.chips[i]
                if chip_value <= max_bet:
                    self.selected_bet += chip_value
                    return True
        return False
    
    def reset(self):
        self.selected_bet = 0


# ==================== 卡牌渲染器 ====================
class CardRenderer:
    """卡牌渲染器"""
    @staticmethod
    def draw_card(screen, card: Card, x: float = None, y: float = None):
        if x is None:
            x = card.x
        if y is None:
            y = card.y
        
        # 创建卡牌表面
        card_surface = pygame.Surface((CARD_WIDTH, CARD_HEIGHT), pygame.SRCALPHA)
        
        if card.face_up:
            # 正面
            # 大小王特殊显示
            if card.suit == 'joker':
                if card.rank == 14:  # 小王
                    pygame.draw.rect(card_surface, COLORS['black'], 
                                   (0, 0, CARD_WIDTH, CARD_HEIGHT), border_radius=8)
                    pygame.draw.rect(card_surface, COLORS['white'], 
                                   (0, 0, CARD_WIDTH, CARD_HEIGHT), 2, border_radius=8)
                    try:
                        joker_font = pygame.font.SysFont('simhei', 28, bold=True)
                    except:
                        joker_font = pygame.font.Font(None, 28)
                    joker_text = joker_font.render('小王', True, COLORS['white'])
                    joker_rect = joker_text.get_rect(center=(CARD_WIDTH//2, CARD_HEIGHT//2))
                    card_surface.blit(joker_text, joker_rect)
                else:  # 大王
                    pygame.draw.rect(card_surface, COLORS['red'], 
                                   (0, 0, CARD_WIDTH, CARD_HEIGHT), border_radius=8)
                    pygame.draw.rect(card_surface, COLORS['gold'], 
                                   (0, 0, CARD_WIDTH, CARD_HEIGHT), 3, border_radius=8)
                    try:
                        joker_font = pygame.font.SysFont('simhei', 28, bold=True)
                    except:
                        joker_font = pygame.font.Font(None, 28)
                    joker_text = joker_font.render('大王', True, COLORS['gold'])
                    joker_rect = joker_text.get_rect(center=(CARD_WIDTH//2, CARD_HEIGHT//2))
                    card_surface.blit(joker_text, joker_rect)
            else:
                # 普通牌
                pygame.draw.rect(card_surface, COLORS['white'], 
                               (0, 0, CARD_WIDTH, CARD_HEIGHT), border_radius=8)
                pygame.draw.rect(card_surface, COLORS['black'], 
                               (0, 0, CARD_WIDTH, CARD_HEIGHT), 2, border_radius=8)
                
                # 花色颜色
                suit_color = COLORS['red'] if card.suit in ['hearts', 'diamonds'] else COLORS['black']
                
                # 绘制点数和花色
                try:
                    rank_font = pygame.font.SysFont('arial', 24, bold=True)
                    suit_font = pygame.font.SysFont('arial', 32)
                except:
                    rank_font = pygame.font.Font(None, 24)
                    suit_font = pygame.font.Font(None, 32)
                
                rank_text = rank_font.render(card.get_display_rank(), True, suit_color)
                suit_text = suit_font.render(card.get_suit_symbol(), True, suit_color)
                
                # 左上角
                card_surface.blit(rank_text, (8, 5))
                card_surface.blit(suit_text, (6, 25))
                
                # 中央大花色
                try:
                    center_font = pygame.font.SysFont('arial', 48)
                except:
                    center_font = pygame.font.Font(None, 48)
                center_suit = center_font.render(card.get_suit_symbol(), True, suit_color)
                center_rect = center_suit.get_rect(center=(CARD_WIDTH//2, CARD_HEIGHT//2))
                card_surface.blit(center_suit, center_rect)
                
                # 右下角（翻转）
                rank_text_rot = pygame.transform.rotate(rank_text, 180)
                suit_text_rot = pygame.transform.rotate(suit_text, 180)
                card_surface.blit(rank_text_rot, (CARD_WIDTH - 24, CARD_HEIGHT - 25))
                card_surface.blit(suit_text_rot, (CARD_WIDTH - 28, CARD_HEIGHT - 55))
        else:
            # 背面
            pygame.draw.rect(card_surface, COLORS['card_back'], 
                           (0, 0, CARD_WIDTH, CARD_HEIGHT), border_radius=8)
            pygame.draw.rect(card_surface, COLORS['white'], 
                           (0, 0, CARD_WIDTH, CARD_HEIGHT), 2, border_radius=8)
            
            # 绘制背面图案
            pattern_rect = pygame.Rect(8, 8, CARD_WIDTH - 16, CARD_HEIGHT - 16)
            pygame.draw.rect(card_surface, (50, 100, 150), pattern_rect, border_radius=5)
            pygame.draw.rect(card_surface, COLORS['gold'], pattern_rect, 2, border_radius=5)
            
            # 中央图案
            for i in range(3):
                for j in range(5):
                    cx = 20 + i * 20
                    cy = 20 + j * 20
                    pygame.draw.circle(card_surface, COLORS['gold'], (cx, cy), 3)
        
        # 绘制阴影
        shadow = pygame.Surface((CARD_WIDTH + 4, CARD_HEIGHT + 4), pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 50))
        screen.blit(shadow, (x + 3, y + 3))
        
        # 绘制卡牌
        screen.blit(card_surface, (x, y))


# ==================== 21点游戏 ====================
class BlackjackGame:
    """21点游戏"""
    def __init__(self, screen, ai_level: int = 2):
        self.screen = screen
        self.deck = Deck(num_decks=2)
        self.player = Player("玩家", chips=1000)
        self.dealer = Player("庄家", is_ai=True, ai_level=3)
        self.state = BlackjackState.BETTING
        self.message = ""
        self.result_timer = 0
        self.ai_level = ai_level
        
        # UI组件
        self.chip_selector = ChipSelector(SCREEN_WIDTH // 2 - 175, SCREEN_HEIGHT - 150)
        self.create_buttons()
        
        # 动画
        self.deal_animation_cards = []
        self.animation_timer = 0
    
    def create_buttons(self):
        center_x = SCREEN_WIDTH // 2
        bottom_y = SCREEN_HEIGHT - 80
        
        self.bet_button = Button(center_x - 60, bottom_y, 120, 45, "确认下注")
        self.hit_button = Button(center_x - 150, bottom_y, 120, 45, "要牌")
        self.stand_button = Button(center_x + 30, bottom_y, 120, 45, "停牌")
        self.double_button = Button(center_x - 150, bottom_y - 55, 120, 45, "加倍")
        self.next_button = Button(center_x - 60, bottom_y, 120, 45, "继续")
        self.back_button = Button(50, 30, 100, 40, "返回", font_size=20)
    
    def start_new_round(self):
        self.deck.reset()
        self.player.clear_hand()
        self.dealer.clear_hand()
        self.chip_selector.reset()
        self.state = BlackjackState.BETTING
        self.message = ""
    
    def place_bet(self, amount: int):
        if amount > 0 and amount <= self.player.chips:
            self.player.bet = amount
            self.player.chips -= amount
            self.state = BlackjackState.DEALING
            self.deal_initial_cards()
    
    def deal_initial_cards(self):
        # 发牌动画位置
        center_x = SCREEN_WIDTH // 2
        
        # 玩家两张明牌
        for i in range(2):
            card = self.deck.deal(face_up=True)
            card.x = SCREEN_WIDTH // 2
            card.y = 0
            card.target_x = center_x - 50 + i * 40
            card.target_y = SCREEN_HEIGHT - 280
            self.player.add_card(card)
        
        # 庄家一明一暗
        for i in range(2):
            card = self.deck.deal(face_up=(i == 0))
            card.x = SCREEN_WIDTH // 2
            card.y = 0
            card.target_x = center_x - 50 + i * 40
            card.target_y = 150
            self.dealer.add_card(card)
        
        self.state = BlackjackState.PLAYER_TURN
        
        # 检查是否有Blackjack
        if self.player.get_blackjack_total() == 21:
            self.player.is_standing = True
            self.state = BlackjackState.DEALER_TURN
    
    def player_hit(self):
        if self.state != BlackjackState.PLAYER_TURN:
            return
        
        card = self.deck.deal(face_up=True)
        card.x = SCREEN_WIDTH // 2
        card.y = 0
        card.target_x = SCREEN_WIDTH // 2 - 50 + len(self.player.hand) * 40
        card.target_y = SCREEN_HEIGHT - 280
        self.player.add_card(card)
        
        if self.player.get_blackjack_total() > 21:
            self.player.is_busted = True
            self.state = BlackjackState.RESULT
            self.message = "爆牌了！庄家获胜"
            self.result_timer = time.time()
        elif self.player.get_blackjack_total() == 21:
            self.player_stand()
    
    def player_stand(self):
        if self.state != BlackjackState.PLAYER_TURN:
            return
        
        self.player.is_standing = True
        self.state = BlackjackState.DEALER_TURN
        
        # 翻开庄家暗牌
        if len(self.dealer.hand) > 1:
            self.dealer.hand[1].face_up = True
    
    def player_double(self):
        if self.state != BlackjackState.PLAYER_TURN:
            return
        if len(self.player.hand) != 2:
            return
        if self.player.chips < self.player.bet:
            return
        
        # 加倍下注
        self.player.chips -= self.player.bet
        self.player.bet *= 2
        
        # 只拿一张牌
        self.player_hit()
        if not self.player.is_busted:
            self.player_stand()
    
    def dealer_play(self):
        """庄家AI逻辑"""
        if self.state != BlackjackState.DEALER_TURN:
            return
        
        dealer_total = self.dealer.get_true_blackjack_total()
        
        # 庄家必须在16点及以下要牌，17点及以上停牌
        if dealer_total < 17:
            card = self.deck.deal(face_up=True)
            card.x = SCREEN_WIDTH // 2
            card.y = 0
            card.target_x = SCREEN_WIDTH // 2 - 50 + len(self.dealer.hand) * 40
            card.target_y = 150
            self.dealer.add_card(card)
            
            if self.dealer.get_true_blackjack_total() > 21:
                self.dealer.is_busted = True
                self.state = BlackjackState.RESULT
                self.message = "庄家爆牌！你赢了！"
                self.player.chips += self.player.bet * 2
                self.result_timer = time.time()
        else:
            self.determine_winner()
    
    def determine_winner(self):
        player_total = self.player.get_blackjack_total()
        dealer_total = self.dealer.get_true_blackjack_total()
        
        self.state = BlackjackState.RESULT
        self.result_timer = time.time()
        
        # 检查是否为Blackjack (21点且只有两张牌)
        player_blackjack = player_total == 21 and len(self.player.hand) == 2
        dealer_blackjack = dealer_total == 21 and len(self.dealer.hand) == 2
        
        if player_blackjack and not dealer_blackjack:
            self.message = "Blackjack！你赢了！"
            self.player.chips += int(self.player.bet * 2.5)
        elif player_total > dealer_total:
            self.message = f"你赢了！{player_total} vs {dealer_total}"
            self.player.chips += self.player.bet * 2
        elif player_total < dealer_total:
            self.message = f"庄家获胜！{player_total} vs {dealer_total}"
        else:
            self.message = f"平局！{player_total} vs {dealer_total}"
            self.player.chips += self.player.bet
    
    def update(self, mouse_pos):
        # 更新按钮状态
        self.back_button.update(mouse_pos)
        
        if self.state == BlackjackState.BETTING:
            self.bet_button.update(mouse_pos)
            self.bet_button.is_enabled = self.chip_selector.selected_bet > 0
        elif self.state == BlackjackState.PLAYER_TURN:
            self.hit_button.update(mouse_pos)
            self.stand_button.update(mouse_pos)
            self.double_button.update(mouse_pos)
            self.double_button.is_enabled = (len(self.player.hand) == 2 and 
                                            self.player.chips >= self.player.bet)
        elif self.state == BlackjackState.DEALER_TURN:
            self.dealer_play()
        elif self.state == BlackjackState.RESULT:
            self.next_button.update(mouse_pos)
        
        # 更新卡牌动画
        for card in self.player.hand + self.dealer.hand:
            card.update_position()
    
    def handle_event(self, event) -> Optional[GameState]:
        if self.back_button.is_clicked(event):
            return GameState.GAME_SELECT
        
        if self.state == BlackjackState.BETTING:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                max_bet = self.player.chips - self.chip_selector.selected_bet
                self.chip_selector.handle_click(event.pos, max_bet)
            
            if self.bet_button.is_clicked(event):
                self.place_bet(self.chip_selector.selected_bet)
        
        elif self.state == BlackjackState.PLAYER_TURN:
            if self.hit_button.is_clicked(event):
                self.player_hit()
            elif self.stand_button.is_clicked(event):
                self.player_stand()
            elif self.double_button.is_clicked(event):
                self.player_double()
        
        elif self.state == BlackjackState.RESULT:
            if self.next_button.is_clicked(event):
                if self.player.chips <= 0:
                    return GameState.GAME_OVER
                self.start_new_round()
        
        return None
    
    def draw(self):
        # 绘制背景
        self.screen.fill(COLORS['background'])
        
        # 绘制牌桌
        table_rect = pygame.Rect(100, 80, SCREEN_WIDTH - 200, SCREEN_HEIGHT - 200)
        pygame.draw.ellipse(self.screen, COLORS['table_green'], table_rect)
        pygame.draw.ellipse(self.screen, COLORS['table_border'], table_rect, 8)
        
        # 绘制标题
        try:
            title_font = pygame.font.SysFont('simhei', 36)
            info_font = pygame.font.SysFont('simhei', 24)
        except:
            title_font = pygame.font.Font(None, 36)
            info_font = pygame.font.Font(None, 24)
        
        title = title_font.render("21点 Blackjack", True, COLORS['gold'])
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 20))
        
        # 绘制筹码信息
        chips_text = info_font.render(f"筹码: ${self.player.chips}", True, COLORS['gold'])
        bet_text = info_font.render(f"当前下注: ${self.player.bet}", True, COLORS['white'])
        self.screen.blit(chips_text, (SCREEN_WIDTH - 200, 30))
        self.screen.blit(bet_text, (SCREEN_WIDTH - 200, 60))
        
        # 绘制庄家区域
        dealer_label = info_font.render("庄家", True, COLORS['white'])
        self.screen.blit(dealer_label, (SCREEN_WIDTH // 2 - 20, 120))
        
        # 绘制庄家点数
        if self.dealer.hand:
            if self.state in [BlackjackState.DEALER_TURN, BlackjackState.RESULT]:
                dealer_total = self.dealer.get_true_blackjack_total()
            else:
                dealer_total = self.dealer.get_blackjack_total()
            total_text = info_font.render(f"点数: {dealer_total}", True, COLORS['white'])
            self.screen.blit(total_text, (SCREEN_WIDTH // 2 + 80, 180))
        
        # 绘制庄家手牌
        for card in self.dealer.hand:
            CardRenderer.draw_card(self.screen, card)
        
        # 绘制玩家区域
        player_label = info_font.render("玩家", True, COLORS['white'])
        self.screen.blit(player_label, (SCREEN_WIDTH // 2 - 20, SCREEN_HEIGHT - 320))
        
        # 绘制玩家点数
        if self.player.hand:
            player_total = self.player.get_blackjack_total()
            total_text = info_font.render(f"点数: {player_total}", True, COLORS['white'])
            self.screen.blit(total_text, (SCREEN_WIDTH // 2 + 80, SCREEN_HEIGHT - 250))
        
        # 绘制玩家手牌
        for card in self.player.hand:
            CardRenderer.draw_card(self.screen, card)
        
        # 绘制UI
        self.back_button.draw(self.screen, info_font)
        
        if self.state == BlackjackState.BETTING:
            self.chip_selector.draw(self.screen, info_font, 
                                   self.player.chips - self.chip_selector.selected_bet)
            self.bet_button.draw(self.screen, info_font)
        
        elif self.state == BlackjackState.PLAYER_TURN:
            self.hit_button.draw(self.screen, info_font)
            self.stand_button.draw(self.screen, info_font)
            self.double_button.draw(self.screen, info_font)
        
        elif self.state == BlackjackState.RESULT:
            # 绘制结果消息
            msg_surface = title_font.render(self.message, True, COLORS['gold'])
            msg_rect = msg_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            
            # 背景框
            bg_rect = msg_rect.inflate(40, 20)
            pygame.draw.rect(self.screen, COLORS['dark_gray'], bg_rect, border_radius=10)
            pygame.draw.rect(self.screen, COLORS['gold'], bg_rect, 3, border_radius=10)
            self.screen.blit(msg_surface, msg_rect)
            
            self.next_button.draw(self.screen, info_font)


# ==================== 德州扑克游戏 ====================
class TexasHoldemGame:
    """德州扑克游戏"""
    def __init__(self, screen, ai_level: int = 2, num_opponents: int = 3):
        self.screen = screen
        self.deck = Deck()
        self.player = Player("玩家", chips=1000)
        self.opponents = [Player(f"AI {i+1}", chips=1000, is_ai=True, ai_level=ai_level) 
                         for i in range(num_opponents)]
        self.all_players = [self.player] + self.opponents
        self.community_cards: List[Card] = []
        self.pot = 0
        self.current_bet = 0
        self.small_blind = 10
        self.big_blind = 20
        self.dealer_index = 0
        self.current_player_index = 0
        self.state = TexasState.BETTING
        self.message = ""
        self.result_timer = 0
        self.ai_level = ai_level
        
        # UI
        self.create_buttons()
        self.bet_amount = 0
        self.min_raise = self.big_blind
    
    def create_buttons(self):
        center_x = SCREEN_WIDTH // 2
        bottom_y = SCREEN_HEIGHT - 80
        
        self.fold_button = Button(center_x - 200, bottom_y, 100, 45, "弃牌")
        self.check_button = Button(center_x - 80, bottom_y, 100, 45, "过牌")
        self.call_button = Button(center_x - 80, bottom_y, 100, 45, "跟注")
        self.raise_button = Button(center_x + 40, bottom_y, 100, 45, "加注")
        self.all_in_button = Button(center_x + 160, bottom_y, 100, 45, "全押")
        self.next_button = Button(center_x - 60, bottom_y, 120, 45, "继续")
        self.back_button = Button(50, 30, 100, 40, "返回", font_size=20)
        
        # 加注滑块
        self.raise_slider_x = center_x - 100
        self.raise_slider_y = bottom_y - 50
        self.raise_slider_width = 200
        self.raise_value = self.big_blind * 2
    
    def start_new_round(self):
        self.deck.reset()
        self.community_cards = []
        self.pot = 0
        self.current_bet = 0
        
        # 重置所有玩家
        active_players = []
        for p in self.all_players:
            p.clear_hand()
            if p.chips > 0:
                active_players.append(p)
        
        if len(active_players) < 2:
            self.state = TexasState.RESULT
            self.message = "游戏结束！"
            return
        
        self.all_players = active_players
        self.dealer_index = (self.dealer_index + 1) % len(self.all_players)
        
        # 收取盲注
        sb_index = (self.dealer_index + 1) % len(self.all_players)
        bb_index = (self.dealer_index + 2) % len(self.all_players)
        
        sb_player = self.all_players[sb_index]
        bb_player = self.all_players[bb_index]
        
        sb_amount = min(self.small_blind, sb_player.chips)
        bb_amount = min(self.big_blind, bb_player.chips)
        
        sb_player.chips -= sb_amount
        sb_player.current_bet = sb_amount
        bb_player.chips -= bb_amount
        bb_player.current_bet = bb_amount
        
        self.pot = sb_amount + bb_amount
        self.current_bet = bb_amount
        
        # 发手牌
        center_x = SCREEN_WIDTH // 2
        for p in self.all_players:
            for i in range(2):
                card = self.deck.deal(face_up=(p == self.player))
                card.x = SCREEN_WIDTH // 2
                card.y = 0
                p.add_card(card)
        
        # 设置玩家手牌位置
        self._set_card_positions()
        
        self.current_player_index = (bb_index + 1) % len(self.all_players)
        self.state = TexasState.PRE_FLOP
        self.min_raise = self.big_blind
        self.raise_value = self.big_blind * 2
    
    def _set_card_positions(self):
        """设置所有玩家手牌位置"""
        center_x = SCREEN_WIDTH // 2
        
        # 玩家位置（底部中央）
        for i, card in enumerate(self.player.hand):
            card.target_x = center_x - 50 + i * 60
            card.target_y = SCREEN_HEIGHT - 250
        
        # AI对手位置 - 调整位置避免重叠
        positions = [
            (250, 350),  # 左边
            (center_x - 30, 180),  # 顶部
            (SCREEN_WIDTH - 350, 350),  # 右边
        ]
        
        for idx, opponent in enumerate(self.opponents):
            if idx < len(positions):
                pos = positions[idx]
                for i, card in enumerate(opponent.hand):
                    card.target_x = pos[0] + i * 30
                    card.target_y = pos[1]
    
    def deal_community_cards(self, count: int):
        """发公共牌"""
        center_x = SCREEN_WIDTH // 2
        start_x = center_x - 150
        
        for i in range(count):
            card = self.deck.deal(face_up=True)
            card.x = SCREEN_WIDTH // 2
            card.y = 0
            card.target_x = start_x + len(self.community_cards) * 65
            card.target_y = SCREEN_HEIGHT // 2 - 20
            self.community_cards.append(card)
    
    def get_active_players(self) -> List[Player]:
        """获取未弃牌的玩家"""
        return [p for p in self.all_players if not p.is_folded and p.chips >= 0]
    
    def next_player(self):
        """移动到下一个玩家"""
        active = self.get_active_players()
        if len(active) <= 1:
            self.end_round()
            return
        
        # 检查是否所有人都已行动且下注相等
        all_equal = all(p.current_bet == self.current_bet or p.is_all_in or p.is_folded 
                       for p in self.all_players)
        all_acted = self.current_player_index == (self.dealer_index + 1) % len(self.all_players)
        
        if all_equal and all_acted:
            self.advance_stage()
            return
        
        # 移动到下一个活跃玩家
        for _ in range(len(self.all_players)):
            self.current_player_index = (self.current_player_index + 1) % len(self.all_players)
            current = self.all_players[self.current_player_index]
            if not current.is_folded and not current.is_all_in:
                break
    
    def advance_stage(self):
        """进入下一阶段"""
        # 重置当前轮下注
        for p in self.all_players:
            p.current_bet = 0
        self.current_bet = 0
        
        if self.state == TexasState.PRE_FLOP:
            self.state = TexasState.FLOP
            self.deal_community_cards(3)
        elif self.state == TexasState.FLOP:
            self.state = TexasState.TURN
            self.deal_community_cards(1)
        elif self.state == TexasState.TURN:
            self.state = TexasState.RIVER
            self.deal_community_cards(1)
        elif self.state == TexasState.RIVER:
            self.state = TexasState.SHOWDOWN
            self.showdown()
            return
        
        # 从庄家左边开始
        self.current_player_index = (self.dealer_index + 1) % len(self.all_players)
        
        # 跳过已弃牌/全押的玩家
        for _ in range(len(self.all_players)):
            current = self.all_players[self.current_player_index]
            if not current.is_folded and not current.is_all_in:
                break
            self.current_player_index = (self.current_player_index + 1) % len(self.all_players)
    
    def player_fold(self):
        self.player.is_folded = True
        self.next_player()
    
    def player_check(self):
        if self.current_bet > self.player.current_bet:
            return  # 不能过牌
        self.next_player()
    
    def player_call(self):
        call_amount = self.current_bet - self.player.current_bet
        call_amount = min(call_amount, self.player.chips)
        
        self.player.chips -= call_amount
        self.player.current_bet += call_amount
        self.pot += call_amount
        
        if self.player.chips == 0:
            self.player.is_all_in = True
        
        self.next_player()
    
    def player_raise(self, amount: int):
        if amount < self.min_raise:
            amount = self.min_raise
        
        total_bet = self.current_bet + amount
        actual_raise = total_bet - self.player.current_bet
        actual_raise = min(actual_raise, self.player.chips)
        
        self.player.chips -= actual_raise
        self.player.current_bet += actual_raise
        self.pot += actual_raise
        self.current_bet = self.player.current_bet
        self.min_raise = amount
        
        if self.player.chips == 0:
            self.player.is_all_in = True
        
        self.next_player()
    
    def player_all_in(self):
        amount = self.player.chips
        self.pot += amount
        self.player.current_bet += amount
        self.player.chips = 0
        self.player.is_all_in = True
        
        if self.player.current_bet > self.current_bet:
            self.current_bet = self.player.current_bet
        
        self.next_player()
    
    def ai_action(self, ai_player: Player):
        """AI行动逻辑"""
        import random
        
        call_amount = self.current_bet - ai_player.current_bet
        
        # 根据AI等级决定策略
        if ai_player.ai_level == 1:
            # 简单AI：随机行动
            action = random.choice(['fold', 'call', 'raise'])
        elif ai_player.ai_level == 2:
            # 中等AI：基于手牌强度
            hand_strength = self._evaluate_hand_strength(ai_player)
            if hand_strength > 0.7:
                action = random.choice(['call', 'raise', 'raise'])
            elif hand_strength > 0.4:
                action = random.choice(['call', 'call', 'check'])
            else:
                action = random.choice(['fold', 'fold', 'call', 'check'])
        else:
            # 困难AI：更复杂的策略
            hand_strength = self._evaluate_hand_strength(ai_player)
            pot_odds = call_amount / (self.pot + call_amount) if call_amount > 0 else 0
            
            if hand_strength > pot_odds + 0.2:
                action = 'raise'
            elif hand_strength > pot_odds:
                action = 'call'
            else:
                action = 'fold' if call_amount > 0 else 'check'
        
        # 执行行动
        if action == 'fold' and call_amount == 0:
            action = 'check'
        
        if action == 'fold':
            ai_player.is_folded = True
        elif action == 'check':
            pass
        elif action == 'call':
            actual_call = min(call_amount, ai_player.chips)
            ai_player.chips -= actual_call
            ai_player.current_bet += actual_call
            self.pot += actual_call
            if ai_player.chips == 0:
                ai_player.is_all_in = True
        elif action == 'raise':
            raise_amount = min(self.min_raise * 2, ai_player.chips)
            total_bet = self.current_bet + raise_amount
            actual_amount = min(total_bet - ai_player.current_bet, ai_player.chips)
            ai_player.chips -= actual_amount
            ai_player.current_bet += actual_amount
            self.pot += actual_amount
            if ai_player.current_bet > self.current_bet:
                self.current_bet = ai_player.current_bet
            if ai_player.chips == 0:
                ai_player.is_all_in = True
    
    def _evaluate_hand_strength(self, player: Player) -> float:
        """评估手牌强度（简化版）"""
        if len(player.hand) < 2:
            return 0.5
        
        card1, card2 = player.hand[0], player.hand[1]
        strength = 0.0
        
        # 对子
        if card1.rank == card2.rank:
            strength += 0.3 + card1.rank * 0.02
        
        # 高牌
        strength += (card1.rank + card2.rank) / 26 * 0.3
        
        # 同花
        if card1.suit == card2.suit:
            strength += 0.1
        
        # 连牌
        if abs(card1.rank - card2.rank) <= 2:
            strength += 0.1
        
        return min(strength, 1.0)
    
    def showdown(self):
        """摊牌"""
        active = self.get_active_players()
        
        # 翻开所有手牌
        for p in active:
            for card in p.hand:
                card.face_up = True
        
        if len(active) == 1:
            winner = active[0]
            winner.chips += self.pot
            self.message = f"{winner.name} 获胜！赢得 ${self.pot}"
        else:
            # 简化的牌型评估
            best_player = max(active, key=lambda p: self._get_hand_rank(p))
            best_player.chips += self.pot
            self.message = f"{best_player.name} 获胜！赢得 ${self.pot}"
        
        self.state = TexasState.RESULT
        self.result_timer = time.time()
    
    def _get_hand_rank(self, player: Player) -> int:
        """获取手牌排名（简化版）"""
        all_cards = player.hand + self.community_cards
        if len(all_cards) < 5:
            return sum(c.rank for c in player.hand)
        
        ranks = sorted([c.rank for c in all_cards], reverse=True)
        suits = [c.suit for c in all_cards]
        
        # 检查同花
        is_flush = any(suits.count(s) >= 5 for s in set(suits))
        
        # 检查顺子
        unique_ranks = sorted(set(ranks), reverse=True)
        is_straight = False
        for i in range(len(unique_ranks) - 4):
            if unique_ranks[i] - unique_ranks[i+4] == 4:
                is_straight = True
                break
        
        # 检查对子、三条等
        rank_counts = {r: ranks.count(r) for r in set(ranks)}
        max_count = max(rank_counts.values())
        pairs = sum(1 for c in rank_counts.values() if c == 2)
        
        # 简单评分
        score = 0
        if is_flush and is_straight:
            score = 8000
        elif max_count == 4:
            score = 7000
        elif max_count == 3 and pairs >= 1:
            score = 6000
        elif is_flush:
            score = 5000
        elif is_straight:
            score = 4000
        elif max_count == 3:
            score = 3000
        elif pairs >= 2:
            score = 2000
        elif pairs == 1:
            score = 1000
        
        score += sum(ranks[:5])
        return score
    
    def end_round(self):
        """结束回合"""
        active = self.get_active_players()
        if len(active) == 1:
            winner = active[0]
            winner.chips += self.pot
            self.message = f"{winner.name} 获胜！赢得 ${self.pot}"
            self.state = TexasState.RESULT
            self.result_timer = time.time()
    
    def update(self, mouse_pos):
        self.back_button.update(mouse_pos)
        
        current = self.all_players[self.current_player_index] if self.all_players else None
        is_player_turn = current == self.player and not self.player.is_folded
        
        # 处理AI玩家的行动
        if current and current.is_ai and not current.is_folded and not current.is_all_in:
            if self.state in [TexasState.PRE_FLOP, TexasState.FLOP, TexasState.TURN, TexasState.RIVER]:
                self.ai_action(current)
                self.next_player()
        
        if is_player_turn and self.state in [TexasState.PRE_FLOP, TexasState.FLOP, 
                                              TexasState.TURN, TexasState.RIVER]:
            self.fold_button.update(mouse_pos)
            
            can_check = self.current_bet <= self.player.current_bet
            self.check_button.is_enabled = can_check
            self.call_button.is_enabled = not can_check
            
            if can_check:
                self.check_button.update(mouse_pos)
            else:
                self.call_button.update(mouse_pos)
            
            self.raise_button.update(mouse_pos)
            self.raise_button.is_enabled = self.player.chips > self.current_bet - self.player.current_bet
            self.all_in_button.update(mouse_pos)
        
        if self.state == TexasState.RESULT:
            self.next_button.update(mouse_pos)
        
        # 更新卡牌位置
        for p in self.all_players:
            for card in p.hand:
                card.update_position()
        for card in self.community_cards:
            card.update_position()
    
    def handle_event(self, event) -> Optional[GameState]:
        if self.back_button.is_clicked(event):
            return GameState.GAME_SELECT
        
        current = self.all_players[self.current_player_index] if self.all_players else None
        is_player_turn = current == self.player and not self.player.is_folded
        
        if is_player_turn and self.state in [TexasState.PRE_FLOP, TexasState.FLOP,
                                              TexasState.TURN, TexasState.RIVER]:
            if self.fold_button.is_clicked(event):
                self.player_fold()
            elif self.check_button.is_clicked(event) and self.check_button.is_enabled:
                self.player_check()
            elif self.call_button.is_clicked(event) and self.call_button.is_enabled:
                self.player_call()
            elif self.raise_button.is_clicked(event) and self.raise_button.is_enabled:
                self.player_raise(self.min_raise * 2)
            elif self.all_in_button.is_clicked(event):
                self.player_all_in()
        
        if self.state == TexasState.RESULT:
            if self.next_button.is_clicked(event):
                if self.player.chips <= 0:
                    return GameState.GAME_OVER
                self.start_new_round()
        
        return None
    
    def draw(self):
        self.screen.fill(COLORS['background'])
        
        # 绘制牌桌 - 调整大小以容纳所有元素
        table_rect = pygame.Rect(100, 80, SCREEN_WIDTH - 200, SCREEN_HEIGHT - 200)
        pygame.draw.ellipse(self.screen, COLORS['table_green'], table_rect)
        pygame.draw.ellipse(self.screen, COLORS['table_border'], table_rect, 8)
        
        try:
            title_font = pygame.font.SysFont('simhei', 32)
            info_font = pygame.font.SysFont('simhei', 22)
            small_font = pygame.font.SysFont('simhei', 18)
        except:
            title_font = pygame.font.Font(None, 32)
            info_font = pygame.font.Font(None, 22)
            small_font = pygame.font.Font(None, 18)
        
        # 标题
        title = title_font.render("德州扑克 Texas Hold'em", True, COLORS['gold'])
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 20))
        
        # 底池 - 调整位置避免遮挡
        pot_text = title_font.render(f"底池: ${self.pot}", True, COLORS['gold'])
        pot_rect = pot_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20))
        # 绘制底池背景
        pot_bg = pot_rect.inflate(30, 15)
        pygame.draw.rect(self.screen, COLORS['dark_gray'], pot_bg, border_radius=10)
        pygame.draw.rect(self.screen, COLORS['gold'], pot_bg, 2, border_radius=10)
        self.screen.blit(pot_text, pot_rect)
        
        # 绘制公共牌
        for card in self.community_cards:
            CardRenderer.draw_card(self.screen, card)
        
        # 绘制玩家信息 - 调整位置避免遮挡
        center_x = SCREEN_WIDTH // 2
        
        # 玩家（底部）- 信息框在卡牌下方
        player_x = center_x - 75
        player_y = SCREEN_HEIGHT - 150
        self._draw_player_info(self.player, player_x, player_y, small_font, 
                               is_current=(self.all_players[self.current_player_index] == self.player))
        
        # AI对手 - 信息框在卡牌左侧或上方
        positions = [
            (120, 320),  # 左边 - 在卡牌左侧
            (center_x - 75, 110),  # 顶部 - 在卡牌上方
            (SCREEN_WIDTH - 280, 320),  # 右边 - 在卡牌右侧
        ]
        
        for idx, opponent in enumerate(self.opponents):
            if idx < len(positions):
                pos = positions[idx]
                is_current = (self.current_player_index < len(self.all_players) and
                            self.all_players[self.current_player_index] == opponent)
                self._draw_player_info(opponent, pos[0], pos[1], small_font, is_current)
        
        # 绘制手牌
        for p in self.all_players:
            for card in p.hand:
                CardRenderer.draw_card(self.screen, card)
        
        # 绘制按钮
        self.back_button.draw(self.screen, info_font)
        
        current = self.all_players[self.current_player_index] if self.all_players else None
        is_player_turn = current == self.player and not self.player.is_folded
        
        if is_player_turn and self.state in [TexasState.PRE_FLOP, TexasState.FLOP,
                                              TexasState.TURN, TexasState.RIVER]:
            self.fold_button.draw(self.screen, info_font)
            
            if self.current_bet <= self.player.current_bet:
                self.check_button.draw(self.screen, info_font)
            else:
                call_amount = self.current_bet - self.player.current_bet
                self.call_button.text = f"跟注 ${call_amount}"
                self.call_button.draw(self.screen, info_font)
            
            self.raise_button.draw(self.screen, info_font)
            self.all_in_button.draw(self.screen, info_font)
        
        if self.state == TexasState.RESULT:
            msg_surface = title_font.render(self.message, True, COLORS['gold'])
            msg_rect = msg_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            bg_rect = msg_rect.inflate(40, 20)
            pygame.draw.rect(self.screen, COLORS['dark_gray'], bg_rect, border_radius=10)
            pygame.draw.rect(self.screen, COLORS['gold'], bg_rect, 3, border_radius=10)
            self.screen.blit(msg_surface, msg_rect)
            self.next_button.draw(self.screen, info_font)
    
    def _draw_player_info(self, player: Player, x: int, y: int, font, is_current: bool = False):
        """绘制玩家信息框"""
        width, height = 160, 75
        
        # 背景 - 半透明效果
        bg_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        color = COLORS['gold'] if is_current else COLORS['dark_gray']
        pygame.draw.rect(bg_surface, (*color, 200), (0, 0, width, height), border_radius=8)
        pygame.draw.rect(bg_surface, COLORS['white'], (0, 0, width, height), 2, border_radius=8)
        self.screen.blit(bg_surface, (x, y))
        
        # 名字
        name_color = COLORS['red'] if player.is_folded else COLORS['black'] if is_current else COLORS['white']
        try:
            name_font = pygame.font.SysFont('simhei', 20, bold=True)
        except:
            name_font = pygame.font.Font(None, 20)
        name_text = name_font.render(player.name, True, name_color)
        self.screen.blit(name_text, (x + 10, y + 8))
        
        # 筹码
        try:
            info_font = pygame.font.SysFont('simhei', 16)
        except:
            info_font = pygame.font.Font(None, 16)
        chips_text = info_font.render(f"${player.chips}", True, COLORS['gold'])
        self.screen.blit(chips_text, (x + 10, y + 35))
        
        # 当前下注
        if player.current_bet > 0:
            bet_text = info_font.render(f"下注: ${player.current_bet}", True, COLORS['white'])
            self.screen.blit(bet_text, (x + 10, y + 53))


# ==================== 炸金花游戏 ====================
class ThreeCardGame:
    """炸金花游戏"""
    def __init__(self, screen, ai_level: int = 2, num_opponents: int = 3):
        self.screen = screen
        self.deck = Deck()
        self.player = Player("玩家", chips=1000)
        self.opponents = [Player(f"AI {i+1}", chips=1000, is_ai=True, ai_level=ai_level)
                         for i in range(num_opponents)]
        self.all_players = [self.player] + self.opponents
        self.pot = 0
        self.base_bet = 10
        self.current_bet = 10
        self.current_player_index = 0
        self.state = ThreeCardState.BETTING
        self.message = ""
        self.result_timer = 0
        self.round_num = 0
        self.player_has_looked = False
        
        self.create_buttons()
    
    def create_buttons(self):
        center_x = SCREEN_WIDTH // 2
        bottom_y = SCREEN_HEIGHT - 80
        
        self.look_button = Button(center_x - 250, bottom_y, 100, 45, "看牌")
        self.follow_button = Button(center_x - 130, bottom_y, 100, 45, "跟注")
        self.raise_button = Button(center_x - 10, bottom_y, 100, 45, "加注")
        self.compare_button = Button(center_x + 110, bottom_y, 100, 45, "比牌")
        self.fold_button = Button(center_x + 230, bottom_y, 100, 45, "弃牌")
        self.next_button = Button(center_x - 60, bottom_y, 120, 45, "继续")
        self.back_button = Button(50, 30, 100, 40, "返回", font_size=20)
    
    def start_new_round(self):
        self.deck.reset()
        self.pot = 0
        self.current_bet = self.base_bet
        self.round_num = 0
        self.player_has_looked = False
        
        # 重置玩家
        active_players = []
        for p in self.all_players:
            p.clear_hand()
            if p.chips >= self.base_bet:
                active_players.append(p)
        
        if len(active_players) < 2:
            self.state = ThreeCardState.RESULT
            self.message = "游戏结束！"
            return
        
        self.all_players = active_players
        
        # 收取底注
        for p in self.all_players:
            p.chips -= self.base_bet
            self.pot += self.base_bet
        
        # 发牌
        center_x = SCREEN_WIDTH // 2
        for p in self.all_players:
            for i in range(3):
                card = self.deck.deal(face_up=False)
                card.x = SCREEN_WIDTH // 2
                card.y = 0
                p.add_card(card)
        
        self._set_card_positions()
        self.current_player_index = 0
        self.state = ThreeCardState.DEALING
    
    def _set_card_positions(self):
        center_x = SCREEN_WIDTH // 2
        
        # 玩家手牌
        for i, card in enumerate(self.player.hand):
            card.target_x = center_x - 80 + i * 50
            card.target_y = SCREEN_HEIGHT - 220
        
        # AI对手
        positions = [
            (200, 280),
            (center_x - 60, 140),
            (SCREEN_WIDTH - 320, 280),
        ]
        
        for idx, opponent in enumerate(self.opponents):
            if idx < len(positions):
                pos = positions[idx]
                for i, card in enumerate(opponent.hand):
                    card.target_x = pos[0] + i * 35
                    card.target_y = pos[1]
    
    def player_look(self):
        """玩家看牌"""
        for card in self.player.hand:
            card.face_up = True
        self.player_has_looked = True
    
    def player_follow(self):
        """跟注"""
        bet = self.current_bet * (2 if self.player_has_looked else 1)
        if self.player.chips >= bet:
            self.player.chips -= bet
            self.pot += bet
            self.next_player_turn()
    
    def player_raise(self):
        """加注"""
        bet = self.current_bet * 2 * (2 if self.player_has_looked else 1)
        if self.player.chips >= bet:
            self.player.chips -= bet
            self.pot += bet
            self.current_bet *= 2
            self.next_player_turn()
    
    def player_fold(self):
        """弃牌"""
        self.player.is_folded = True
        self.check_round_end()
    
    def player_compare(self):
        """比牌"""
        # 选择一个对手比牌
        active_opponents = [p for p in self.opponents if not p.is_folded]
        if not active_opponents:
            return
        
        opponent = random.choice(active_opponents)
        
        # 支付比牌费用
        compare_cost = self.current_bet * (2 if self.player_has_looked else 1)
        if self.player.chips < compare_cost:
            return
        
        self.player.chips -= compare_cost
        self.pot += compare_cost
        
        # 比较牌型
        player_rank = self._get_hand_rank(self.player)
        opponent_rank = self._get_hand_rank(opponent)
        
        # 显示对方的牌
        for card in opponent.hand:
            card.face_up = True
        for card in self.player.hand:
            card.face_up = True
        
        if player_rank >= opponent_rank:
            opponent.is_folded = True
            self.message = f"你赢了与{opponent.name}的比牌！"
        else:
            self.player.is_folded = True
            self.message = f"你输了与{opponent.name}的比牌！"
        
        self.check_round_end()
    
    def _get_hand_rank(self, player: Player) -> Tuple[int, List[int]]:
        """计算炸金花牌型"""
        if len(player.hand) != 3:
            return (0, [0, 0, 0])
        
        cards = player.hand
        ranks = sorted([c.rank for c in cards], reverse=True)
        # A作为14处理
        ranks = [14 if r == 1 else r for r in ranks]
        ranks.sort(reverse=True)
        
        suits = [c.suit for c in cards]
        is_flush = len(set(suits)) == 1
        is_straight = (ranks[0] - ranks[2] == 2 and len(set(ranks)) == 3) or \
                     (set(ranks) == {14, 3, 2})  # A23顺子
        
        rank_counts = {}
        for r in ranks:
            rank_counts[r] = rank_counts.get(r, 0) + 1
        
        max_count = max(rank_counts.values())
        
        # 豹子
        if max_count == 3:
            return (6, ranks)
        # 同花顺
        if is_flush and is_straight:
            return (5, ranks)
        # 同花
        if is_flush:
            return (4, ranks)
        # 顺子
        if is_straight:
            return (3, ranks)
        # 对子
        if max_count == 2:
            pair_rank = [r for r, c in rank_counts.items() if c == 2][0]
            kicker = [r for r, c in rank_counts.items() if c == 1][0]
            return (2, [pair_rank, kicker])
        # 高牌
        return (1, ranks)
    
    def next_player_turn(self):
        """下一个玩家"""
        self.round_num += 1
        
        for _ in range(len(self.all_players)):
            self.current_player_index = (self.current_player_index + 1) % len(self.all_players)
            current = self.all_players[self.current_player_index]
            if not current.is_folded:
                break
        
        self.check_round_end()
        
        if self.state == ThreeCardState.DEALING:
            current = self.all_players[self.current_player_index]
            if current.is_ai and not current.is_folded:
                self.ai_action(current)
    
    def ai_action(self, ai_player: Player):
        """AI行动"""
        import random
        
        hand_rank = self._get_hand_rank(ai_player)
        
        # 根据牌型和AI等级决定行动
        if ai_player.ai_level == 1:
            action = random.choice(['follow', 'follow', 'raise', 'fold'])
        elif ai_player.ai_level == 2:
            if hand_rank[0] >= 4:  # 同花或以上
                action = random.choice(['raise', 'raise', 'follow'])
            elif hand_rank[0] >= 2:  # 对子或以上
                action = random.choice(['follow', 'follow', 'raise'])
            else:
                action = random.choice(['follow', 'fold', 'fold'])
        else:
            if hand_rank[0] >= 5:
                action = 'raise'
            elif hand_rank[0] >= 3:
                action = random.choice(['follow', 'raise'])
            elif hand_rank[0] >= 2:
                action = 'follow'
            else:
                action = random.choice(['follow', 'fold'])
        
        bet_mult = 1  # AI默认不看牌
        
        if action == 'fold':
            ai_player.is_folded = True
        elif action == 'follow':
            bet = self.current_bet * bet_mult
            if ai_player.chips >= bet:
                ai_player.chips -= bet
                self.pot += bet
        elif action == 'raise':
            bet = self.current_bet * 2 * bet_mult
            if ai_player.chips >= bet:
                ai_player.chips -= bet
                self.pot += bet
                self.current_bet *= 2
        
        self.next_player_turn()
    
    def check_round_end(self):
        """检查回合是否结束"""
        active = [p for p in self.all_players if not p.is_folded]
        
        if len(active) == 1:
            winner = active[0]
            winner.chips += self.pot
            self.message = f"{winner.name} 获胜！赢得 ${self.pot}"
            
            # 显示所有牌
            for p in self.all_players:
                for card in p.hand:
                    card.face_up = True
            
            self.state = ThreeCardState.RESULT
            self.result_timer = time.time()
        elif self.round_num >= len(self.all_players) * 3:
            # 最终摊牌
            self.showdown()
    
    def showdown(self):
        """摊牌"""
        active = [p for p in self.all_players if not p.is_folded]
        
        for p in active:
            for card in p.hand:
                card.face_up = True
        
        best_player = max(active, key=lambda p: self._get_hand_rank(p))
        best_player.chips += self.pot
        
        rank_names = {1: "高牌", 2: "对子", 3: "顺子", 4: "同花", 5: "同花顺", 6: "豹子"}
        hand_rank = self._get_hand_rank(best_player)[0]
        rank_name = rank_names.get(hand_rank, "")
        
        self.message = f"{best_player.name} 以{rank_name}获胜！赢得 ${self.pot}"
        self.state = ThreeCardState.RESULT
        self.result_timer = time.time()
    
    def update(self, mouse_pos):
        self.back_button.update(mouse_pos)
        
        if self.state == ThreeCardState.DEALING:
            current = self.all_players[self.current_player_index]
            if current == self.player and not self.player.is_folded:
                self.look_button.update(mouse_pos)
                self.look_button.is_enabled = not self.player_has_looked
                self.follow_button.update(mouse_pos)
                self.raise_button.update(mouse_pos)
                self.compare_button.update(mouse_pos)
                self.fold_button.update(mouse_pos)
        
        if self.state == ThreeCardState.RESULT:
            self.next_button.update(mouse_pos)
        
        for p in self.all_players:
            for card in p.hand:
                card.update_position()
    
    def handle_event(self, event) -> Optional[GameState]:
        if self.back_button.is_clicked(event):
            return GameState.GAME_SELECT
        
        if self.state == ThreeCardState.DEALING:
            current = self.all_players[self.current_player_index]
            if current == self.player and not self.player.is_folded:
                if self.look_button.is_clicked(event) and not self.player_has_looked:
                    self.player_look()
                elif self.follow_button.is_clicked(event):
                    self.player_follow()
                elif self.raise_button.is_clicked(event):
                    self.player_raise()
                elif self.compare_button.is_clicked(event):
                    self.player_compare()
                elif self.fold_button.is_clicked(event):
                    self.player_fold()
        
        if self.state == ThreeCardState.RESULT:
            if self.next_button.is_clicked(event):
                if self.player.chips < self.base_bet:
                    return GameState.GAME_OVER
                self.start_new_round()
        
        return None
    
    def draw(self):
        self.screen.fill(COLORS['background'])
        
        # 牌桌
        table_rect = pygame.Rect(150, 100, SCREEN_WIDTH - 300, SCREEN_HEIGHT - 250)
        pygame.draw.ellipse(self.screen, COLORS['table_green'], table_rect)
        pygame.draw.ellipse(self.screen, COLORS['table_border'], table_rect, 8)
        
        try:
            title_font = pygame.font.SysFont('simhei', 32)
            info_font = pygame.font.SysFont('simhei', 22)
        except:
            title_font = pygame.font.Font(None, 32)
            info_font = pygame.font.Font(None, 22)
        
        # 标题
        title = title_font.render("炸金花 Three Card Poker", True, COLORS['gold'])
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 20))
        
        # 底池
        pot_text = info_font.render(f"底池: ${self.pot}", True, COLORS['gold'])
        pot_rect = pot_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(pot_text, pot_rect)
        
        # 当前下注
        bet_text = info_font.render(f"当前注: ${self.current_bet}", True, COLORS['white'])
        self.screen.blit(bet_text, (SCREEN_WIDTH // 2 - 50, SCREEN_HEIGHT // 2 + 30))
        
        center_x = SCREEN_WIDTH // 2
        
        # 绘制玩家信息
        player_x = center_x - 100
        player_y = SCREEN_HEIGHT - 260
        is_player_turn = (self.current_player_index == 0 and 
                         not self.player.is_folded and 
                         self.state == ThreeCardState.DEALING)
        self._draw_player_info(self.player, player_x, player_y, info_font, is_player_turn)
        
        # AI对手
        positions = [
            (150, 240),
            (center_x - 75, 90),
            (SCREEN_WIDTH - 250, 240),
        ]
        
        for idx, opponent in enumerate(self.opponents):
            if idx < len(positions):
                pos = positions[idx]
                is_current = (self.all_players[self.current_player_index] == opponent and
                            not opponent.is_folded and
                            self.state == ThreeCardState.DEALING)
                self._draw_player_info(opponent, pos[0], pos[1], info_font, is_current)
        
        # 绘制手牌
        for p in self.all_players:
            for card in p.hand:
                CardRenderer.draw_card(self.screen, card)
        
        # 按钮
        self.back_button.draw(self.screen, info_font)
        
        if self.state == ThreeCardState.DEALING:
            current = self.all_players[self.current_player_index]
            if current == self.player and not self.player.is_folded:
                self.look_button.draw(self.screen, info_font)
                self.follow_button.draw(self.screen, info_font)
                self.raise_button.draw(self.screen, info_font)
                self.compare_button.draw(self.screen, info_font)
                self.fold_button.draw(self.screen, info_font)
        
        if self.state == ThreeCardState.RESULT:
            msg_surface = title_font.render(self.message, True, COLORS['gold'])
            msg_rect = msg_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50))
            bg_rect = msg_rect.inflate(40, 20)
            pygame.draw.rect(self.screen, COLORS['dark_gray'], bg_rect, border_radius=10)
            pygame.draw.rect(self.screen, COLORS['gold'], bg_rect, 3, border_radius=10)
            self.screen.blit(msg_surface, msg_rect)
            self.next_button.draw(self.screen, info_font)
    
    def _draw_player_info(self, player: Player, x: int, y: int, font, is_current: bool = False):
        width, height = 150, 50
        
        color = COLORS['gold'] if is_current else COLORS['dark_gray']
        if player.is_folded:
            color = (80, 80, 80)
        
        bg_rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(self.screen, color, bg_rect, border_radius=8)
        pygame.draw.rect(self.screen, COLORS['white'], bg_rect, 2, border_radius=8)
        
        name_color = COLORS['red'] if player.is_folded else COLORS['white']
        name_text = font.render(player.name, True, name_color)
        self.screen.blit(name_text, (x + 10, y + 5))
        
        chips_text = font.render(f"${player.chips}", True, COLORS['gold'])
        self.screen.blit(chips_text, (x + 10, y + 25))


# ==================== 斗地主游戏 ====================
class LandlordGame:
    """斗地主游戏"""
    def __init__(self, screen, ai_level: int = 2):
        self.screen = screen
        self.deck = self._create_landlord_deck()
        self.player = Player("玩家", chips=0)
        self.ai1 = Player("农民1", chips=0, is_ai=True, ai_level=ai_level)
        self.ai2 = Player("农民2", chips=0, is_ai=True, ai_level=ai_level)
        self.all_players = [self.player, self.ai1, self.ai2]
        
        # 游戏状态
        self.state = LandlordState.DEALING
        self.landlord = None
        self.landlord_cards = []  # 地主牌（3张）
        self.current_player_index = 0
        self.last_play = None  # 上一次出的牌
        self.last_player = None  # 上一个出牌的玩家
        self.pass_count = 0  # 连续过牌次数
        self.message = ""
        self.result_timer = 0
        self.ai_level = ai_level
        
        # 叫地主相关
        self.bid_scores = {self.player: 0, self.ai1: 0, self.ai2: 0}
        self.current_bid = 0
        
        # 选中的牌
        self.selected_cards = []
        
        # AI出牌延迟（修复看不到AI出牌的问题）
        self.ai_action_timer = 0
        self.ai_action_delay = 1.0  # 1秒延迟
        self.waiting_for_ai = False
        
        # 显示上次出的牌
        self.last_play_display = []
        self.last_play_timer = 0
        
        self.create_buttons()
    
    def create_buttons(self):
        center_x = SCREEN_WIDTH // 2
        bottom_y = SCREEN_HEIGHT - 80
        
        # 叫地主按钮
        self.bid_1_button = Button(center_x - 180, bottom_y, 80, 45, "1分")
        self.bid_2_button = Button(center_x - 90, bottom_y, 80, 45, "2分")
        self.bid_3_button = Button(center_x, bottom_y, 80, 45, "3分")
        self.pass_bid_button = Button(center_x + 90, bottom_y, 80, 45, "不叫")
        
        # 出牌按钮
        self.play_button = Button(center_x - 90, bottom_y, 80, 45, "出牌")
        self.pass_button = Button(center_x + 20, bottom_y, 80, 45, "不出")
        self.hint_button = Button(center_x - 180, bottom_y, 80, 45, "提示")
        
        self.next_button = Button(center_x - 60, bottom_y, 120, 45, "继续")
        self.back_button = Button(50, 30, 100, 40, "返回", font_size=20)
    
    def _create_landlord_deck(self):
        """创建斗地主专用牌组（包含大小王）"""
        deck = Deck()
        deck.cards = []
        suits = ['hearts', 'diamonds', 'clubs', 'spades']
        
        # 添加普通牌 3-K, A, 2
        for suit in suits:
            for rank in range(3, 14):  # 3-K
                deck.cards.append(Card(suit=suit, rank=rank))
            deck.cards.append(Card(suit=suit, rank=1))  # A
            deck.cards.append(Card(suit=suit, rank=2))  # 2
        
        # 添加大小王
        deck.cards.append(Card(suit='joker', rank=14, face_up=True))  # 小王
        deck.cards.append(Card(suit='joker', rank=15, face_up=True))  # 大王
        
        deck.shuffle()
        return deck
    
    def start_new_round(self):
        """开始新一局"""
        self.deck = self._create_landlord_deck()
        self.state = LandlordState.DEALING
        self.landlord = None
        self.landlord_cards = []
        self.last_play = None
        self.last_player = None
        self.pass_count = 0
        self.message = ""
        self.selected_cards = []
        self.bid_scores = {self.player: 0, self.ai1: 0, self.ai2: 0}
        self.current_bid = 0
        self.waiting_for_ai = False
        self.last_play_display = []
        self.last_play_timer = 0
        
        # 清空手牌
        for p in self.all_players:
            p.clear_hand()
        
        # 发牌：每人17张，留3张作为地主牌
        for _ in range(17):
            for p in self.all_players:
                card = self.deck.deal(face_up=(p == self.player))
                p.add_card(card)
        
        # 地主牌（暗牌）
        for _ in range(3):
            card = self.deck.deal(face_up=False)
            self.landlord_cards.append(card)
        
        # 排序手牌（修复排序问题：3-K-A-2-小王-大王）
        for p in self.all_players:
            p.hand.sort(key=lambda c: (c.rank if c.rank >= 3 else c.rank + 13, c.suit))
        
        # 设置卡牌位置
        self._set_card_positions()
        
        # 进入叫地主阶段
        self.state = LandlordState.BIDDING
        self.current_player_index = 0
    
    def _set_card_positions(self):
        """设置卡牌位置"""
        center_x = SCREEN_WIDTH // 2
        
        # 玩家手牌（底部扇形展开）
        num_cards = len(self.player.hand)
        card_spacing = min(40, (SCREEN_WIDTH - 200) // max(num_cards, 1))
        start_x = center_x - (num_cards * card_spacing) // 2
        
        for i, card in enumerate(self.player.hand):
            card.target_x = start_x + i * card_spacing
            card.target_y = SCREEN_HEIGHT - 180
            if card in self.selected_cards:
                card.target_y -= 20
        
        # AI1手牌（左侧）
        for i, card in enumerate(self.ai1.hand):
            card.target_x = 50
            card.target_y = 200 + i * 15
        
        # AI2手牌（右侧）
        for i, card in enumerate(self.ai2.hand):
            card.target_x = SCREEN_WIDTH - 130
            card.target_y = 200 + i * 15
        
        # 地主牌位置
        for i, card in enumerate(self.landlord_cards):
            card.target_x = center_x - 120 + i * 60
            card.target_y = 80
    
    def handle_bidding(self, bid: int):
        """处理叫地主"""
        current = self.all_players[self.current_player_index]
        
        if bid > self.current_bid:
            self.bid_scores[current] = bid
            self.current_bid = bid
            self.message = f"{current.name} 叫 {bid} 分"
        else:
            self.message = f"{current.name} 不叫"
        
        # 下一个玩家
        self.current_player_index = (self.current_player_index + 1) % 3
        
        # 检查是否所有人都叫过了
        if self.current_player_index == 0:
            # 确定地主
            if self.current_bid > 0:
                self.landlord = max(self.bid_scores, key=self.bid_scores.get)
                self.message = f"{self.landlord.name} 成为地主！"
                
                # 地主获得3张底牌
                for card in self.landlord_cards:
                    card.face_up = True
                    self.landlord.add_card(card)
                
                # 重新排序地主手牌（修复顺序混乱问题）
                self.landlord.hand.sort(key=lambda c: (c.rank if c.rank >= 3 else c.rank + 13, c.suit))
                
                # 重新排序所有玩家手牌以保持一致性
                for p in self.all_players:
                    p.hand.sort(key=lambda c: (c.rank if c.rank >= 3 else c.rank + 13, c.suit))
                
                self._set_card_positions()
                
                # 地主先出牌
                self.current_player_index = self.all_players.index(self.landlord)
                self.state = LandlordState.PLAYING
            else:
                # 没人叫地主，重新开始
                self.start_new_round()
    
    def ai_bid(self, ai_player: Player):
        """AI叫地主逻辑"""
        import random
        
        # 简单评估手牌强度
        strength = self._evaluate_landlord_hand(ai_player)
        
        if ai_player.ai_level == 1:
            # 简单AI：随机叫
            if strength > 0.5 and self.current_bid < 3:
                bid = random.randint(self.current_bid + 1, 3)
            else:
                bid = 0
        elif ai_player.ai_level == 2:
            # 中等AI：基于手牌强度
            if strength > 0.7 and self.current_bid < 3:
                bid = 3
            elif strength > 0.6 and self.current_bid < 2:
                bid = 2
            elif strength > 0.5 and self.current_bid < 1:
                bid = 1
            else:
                bid = 0
        else:
            # 困难AI：更精确的评估
            if strength > 0.75:
                bid = 3
            elif strength > 0.65 and self.current_bid < 2:
                bid = 2
            elif strength > 0.55 and self.current_bid < 1:
                bid = 1
            else:
                bid = 0
        
        self.handle_bidding(bid)
    
    def _evaluate_landlord_hand(self, player: Player) -> float:
        """评估手牌强度（用于叫地主）"""
        if not player.hand:
            return 0.0
        
        strength = 0.0
        ranks = [c.rank for c in player.hand]
        
        # 大小王
        if 14 in ranks:  # 小王
            strength += 0.15
        if 15 in ranks:  # 大王
            strength += 0.15
        
        # 2的数量
        strength += ranks.count(2) * 0.08
        
        # A的数量
        strength += ranks.count(1) * 0.05
        
        # 检查炸弹
        from collections import Counter
        rank_counts = Counter(ranks)
        for count in rank_counts.values():
            if count == 4:
                strength += 0.2
            elif count == 3:
                strength += 0.08
            elif count == 2:
                strength += 0.03
        
        return min(strength, 1.0)
    
    def toggle_card_selection(self, card: Card):
        """切换卡牌选中状态"""
        if card in self.selected_cards:
            self.selected_cards.remove(card)
        else:
            self.selected_cards.append(card)
        self._set_card_positions()
    
    def get_hint(self):
        """获取出牌提示"""
        current = self.all_players[self.current_player_index]
        
        if current != self.player:
            return
        
        # 清空当前选择
        self.selected_cards = []
        
        # 如果是首次出牌，推荐最小的牌
        if self.last_play is None:
            hint_cards = self._find_best_first_play()
        else:
            # 找到能压过上家的最小牌型
            hint_cards = self._find_cards_to_beat(self.last_play)
        
        if hint_cards:
            self.selected_cards = hint_cards
            self._set_card_positions()
            card_type = self._get_card_type(hint_cards)
            if card_type:
                self.message = f"提示: {card_type[0]} ({len(hint_cards)}张)"
            else:
                self.message = "提示: 出这些牌"
        else:
            self.message = "没有可以出的牌，建议不出"
    
    def _find_best_first_play(self) -> List[Card]:
        """找到首次出牌的最佳选择（出最小的单张）"""
        if not self.player.hand:
            return []
        
        # 按点数排序，找最小的单张
        sorted_hand = sorted(self.player.hand, key=lambda c: (c.rank if c.rank >= 3 else c.rank + 13))
        return [sorted_hand[0]]
    
    def _find_cards_to_beat(self, last_cards: List[Card]) -> List[Card]:
        """找到能压过上家的最小牌型"""
        last_type = self._get_card_type(last_cards)
        if not last_type:
            return []
        
        type_name, last_value = last_type
        player_hand = self.player.hand
        
        # 先尝试找相同牌型
        if type_name == "单张":
            return self._find_single_to_beat(last_value)
        elif type_name == "对子":
            return self._find_pair_to_beat(last_value)
        elif type_name == "三张":
            return self._find_triple_to_beat(last_value)
        elif type_name == "三带一":
            return self._find_triple_with_single_to_beat(last_value)
        elif type_name == "三带二":
            return self._find_triple_with_pair_to_beat(last_value)
        elif type_name == "顺子":
            return self._find_straight_to_beat(last_cards, last_value)
        elif type_name == "连对":
            return self._find_consecutive_pairs_to_beat(last_cards, last_value)
        elif type_name == "炸弹":
            return self._find_bomb_to_beat(last_value)
        
        # 如果找不到相同牌型，尝试用炸弹
        bomb = self._find_any_bomb()
        if bomb:
            return bomb
        
        # 尝试用王炸
        if self._has_joker_bomb():
            return [c for c in player_hand if c.rank in [14, 15]]
        
        return []
    
    def _find_single_to_beat(self, last_value: int) -> List[Card]:
        """找到能压过的单张"""
        for card in sorted(self.player.hand, key=lambda c: (c.rank if c.rank >= 3 else c.rank + 13)):
            if card.rank > last_value:
                return [card]
        return []
    
    def _find_pair_to_beat(self, last_value: int) -> List[Card]:
        """找到能压过的对子"""
        from collections import Counter
        ranks = [c.rank for c in self.player.hand]
        rank_counts = Counter(ranks)
        
        for rank in sorted(rank_counts.keys(), key=lambda r: (r if r >= 3 else r + 13)):
            if rank_counts[rank] >= 2 and rank > last_value:
                cards = [c for c in self.player.hand if c.rank == rank][:2]
                return cards
        return []
    
    def _find_triple_to_beat(self, last_value: int) -> List[Card]:
        """找到能压过的三张"""
        from collections import Counter
        ranks = [c.rank for c in self.player.hand]
        rank_counts = Counter(ranks)
        
        for rank in sorted(rank_counts.keys(), key=lambda r: (r if r >= 3 else r + 13)):
            if rank_counts[rank] >= 3 and rank > last_value:
                cards = [c for c in self.player.hand if c.rank == rank][:3]
                return cards
        return []
    
    def _find_triple_with_single_to_beat(self, last_value: int) -> List[Card]:
        """找到能压过的三带一"""
        from collections import Counter
        ranks = [c.rank for c in self.player.hand]
        rank_counts = Counter(ranks)
        
        for rank in sorted(rank_counts.keys(), key=lambda r: (r if r >= 3 else r + 13)):
            if rank_counts[rank] >= 3 and rank > last_value:
                triple_cards = [c for c in self.player.hand if c.rank == rank][:3]
                # 找一张最小的单张
                remaining = [c for c in self.player.hand if c not in triple_cards]
                if remaining:
                    single = min(remaining, key=lambda c: (c.rank if c.rank >= 3 else c.rank + 13))
                    return triple_cards + [single]
        return []
    
    def _find_triple_with_pair_to_beat(self, last_value: int) -> List[Card]:
        """找到能压过的三带二"""
        from collections import Counter
        ranks = [c.rank for c in self.player.hand]
        rank_counts = Counter(ranks)
        
        for rank in sorted(rank_counts.keys(), key=lambda r: (r if r >= 3 else r + 13)):
            if rank_counts[rank] >= 3 and rank > last_value:
                triple_cards = [c for c in self.player.hand if c.rank == rank][:3]
                # 找一对最小的对子
                remaining = [c for c in self.player.hand if c not in triple_cards]
                remaining_ranks = [c.rank for c in remaining]
                remaining_counts = Counter(remaining_ranks)
                
                for pair_rank in sorted(remaining_counts.keys(), key=lambda r: (r if r >= 3 else r + 13)):
                    if remaining_counts[pair_rank] >= 2:
                        pair_cards = [c for c in remaining if c.rank == pair_rank][:2]
                        return triple_cards + pair_cards
        return []
    
    def _find_straight_to_beat(self, last_cards: List[Card], last_value: int) -> List[Card]:
        """找到能压过的顺子"""
        n = len(last_cards)
        from collections import Counter
        ranks = [c.rank for c in self.player.hand]
        rank_counts = Counter(ranks)
        
        # 尝试找相同长度的顺子
        for start_rank in range(3, 15 - n + 1):
            if all(rank_counts[r] >= 1 for r in range(start_rank, start_rank + n)):
                if start_rank + n - 1 > last_value:
                    cards = []
                    for r in range(start_rank, start_rank + n):
                        card = next(c for c in self.player.hand if c.rank == r)
                        cards.append(card)
                    return cards
        return []
    
    def _find_consecutive_pairs_to_beat(self, last_cards: List[Card], last_value: int) -> List[Card]:
        """找到能压过的连对"""
        n = len(last_cards) // 2
        from collections import Counter
        ranks = [c.rank for c in self.player.hand]
        rank_counts = Counter(ranks)
        
        # 尝试找相同长度的连对
        for start_rank in range(3, 15 - n + 1):
            if all(rank_counts[r] >= 2 for r in range(start_rank, start_rank + n)):
                if start_rank + n - 1 > last_value:
                    cards = []
                    for r in range(start_rank, start_rank + n):
                        pair = [c for c in self.player.hand if c.rank == r][:2]
                        cards.extend(pair)
                    return cards
        return []
    
    def _find_bomb_to_beat(self, last_value: int) -> List[Card]:
        """找到能压过的炸弹"""
        from collections import Counter
        ranks = [c.rank for c in self.player.hand]
        rank_counts = Counter(ranks)
        
        for rank in sorted(rank_counts.keys(), key=lambda r: (r if r >= 3 else r + 13)):
            if rank_counts[rank] == 4 and rank > last_value:
                cards = [c for c in self.player.hand if c.rank == rank]
                return cards
        return []
    
    def _find_any_bomb(self) -> List[Card]:
        """找到任意炸弹"""
        from collections import Counter
        ranks = [c.rank for c in self.player.hand]
        rank_counts = Counter(ranks)
        
        for rank in sorted(rank_counts.keys(), key=lambda r: (r if r >= 3 else r + 13)):
            if rank_counts[rank] == 4:
                cards = [c for c in self.player.hand if c.rank == rank]
                return cards
        return []
    
    def _has_joker_bomb(self) -> bool:
        """检查是否有王炸"""
        ranks = [c.rank for c in self.player.hand]
        return 14 in ranks and 15 in ranks
    
    def play_cards(self):
        """出牌"""
        if not self.selected_cards:
            return
        
        current = self.all_players[self.current_player_index]
        
        # 验证牌型
        card_type = self._get_card_type(self.selected_cards)
        if card_type is None:
            self.message = "不是有效的牌型！"
            return
        
        # 如果不是首次出牌，需要比较大小
        if self.last_play is not None:
            if not self._can_beat(self.selected_cards, self.last_play):
                self.message = "牌型不符或太小！"
                return
        
        # 出牌成功
        for card in self.selected_cards:
            current.hand.remove(card)
        
        self.last_play = self.selected_cards.copy()
        self.last_player = current
        
        # 保存出牌用于显示
        self.last_play_display = self.selected_cards.copy()
        self.last_play_timer = time.time()
        
        self.selected_cards = []
        self.pass_count = 0
        self.message = f"{current.name} 出牌"
        
        # 检查是否获胜
        if len(current.hand) == 0:
            self.end_game(current)
            return
        
        # 下一个玩家
        self.next_turn()
    
    def pass_turn(self):
        """不出/过"""
        current = self.all_players[self.current_player_index]
        
        # 如果是自己上次出的牌，不能过
        if self.last_player == current:
            self.message = "不能过，必须出牌！"
            return
        
        self.pass_count += 1
        self.message = f"{current.name} 不出"
        
        # 如果连续两个人过，则上一个出牌的人继续出
        if self.pass_count >= 2:
            self.last_play = None
            self.last_player = None
            self.pass_count = 0
            self.message = f"{current.name} 不出，{self.all_players[self.current_player_index].name} 继续出牌"
        else:
            self.next_turn()
    
    def next_turn(self):
        """下一个玩家回合"""
        self.current_player_index = (self.current_player_index + 1) % 3
        self._set_card_positions()
    
    def _get_card_type(self, cards: List[Card]) -> Optional[Tuple[str, int]]:
        """
        判断牌型
        返回: (牌型名称, 主要点数) 或 None
        """
        if not cards:
            return None
        
        n = len(cards)
        ranks = sorted([c.rank for c in cards])
        
        from collections import Counter
        rank_counts = Counter(ranks)
        counts = sorted(rank_counts.values(), reverse=True)
        
        # 单张
        if n == 1:
            return ("单张", ranks[0])
        
        # 王炸（必须在对子之前检查）
        if n == 2 and 14 in ranks and 15 in ranks:
            return ("王炸", 15)
        
        # 对子
        if n == 2 and counts == [2]:
            return ("对子", ranks[0])
        
        # 三张
        if n == 3 and counts == [3]:
            return ("三张", ranks[0])
        
        # 炸弹（必须在三带一之前检查）
        if n == 4 and counts == [4]:
            return ("炸弹", ranks[0])
        
        # 三带一
        if n == 4 and counts == [3, 1]:
            main_rank = [r for r, c in rank_counts.items() if c == 3][0]
            return ("三带一", main_rank)
        
        # 三带二
        if n == 5 and counts == [3, 2]:
            main_rank = [r for r, c in rank_counts.items() if c == 3][0]
            return ("三带二", main_rank)
        
        # 顺子（至少5张，不能包含2和王）
        if n >= 5 and counts == [1] * n:
            # 检查是否所有牌都小于2（rank < 2 或 rank在3-13之间）
            # 在斗地主中，顺子只能是3-4-5...到A（rank=1），不能包含2（rank=2）和王（rank>=14）
            if all(3 <= r <= 13 or r == 1 for r in ranks):
                # 处理A的特殊情况：A可以在顺子的开头（A-3-4-5-6）或结尾（10-J-Q-K-A）
                # 但在我们的实现中，A的rank=1，需要特殊处理
                
                # 检查是否是连续的
                # 如果包含A（rank=1），A只能作为最大的牌（10-J-Q-K-A）
                if 1 in ranks:
                    # A在顺子中，检查是否是10-J-Q-K-A
                    if ranks == [1, 10, 11, 12, 13]:
                        return ("顺子", 1)  # A作为最大
                    else:
                        return None  # A不能在其他位置
                else:
                    # 不包含A，检查是否连续
                    if ranks[-1] - ranks[0] == n - 1:
                        return ("顺子", ranks[-1])
        
        # 连对（至少3对，不能包含2和王）
        if n >= 6 and n % 2 == 0 and counts == [2] * (n // 2):
            unique_ranks = sorted(set(ranks))
            if len(unique_ranks) == n // 2:
                # 检查是否所有牌都小于2（不包含2和王）
                if all(3 <= r <= 13 or r == 1 for r in unique_ranks):
                    # 处理A的情况
                    if 1 in unique_ranks:
                        # A在连对中，检查是否是J-Q-K-A
                        if unique_ranks == [1, 11, 12, 13]:
                            return ("连对", 1)
                        else:
                            return None
                    else:
                        # 检查是否连续
                        if unique_ranks[-1] - unique_ranks[0] == len(unique_ranks) - 1:
                            return ("连对", unique_ranks[-1])
        
        # 飞机（连续的三张，不能包含2和王）
        if n >= 6 and n % 3 == 0:
            if counts == [3] * (n // 3):
                unique_ranks = sorted(set(ranks))
                if len(unique_ranks) == n // 3:
                    # 检查是否所有牌都小于2（不包含2和王）
                    if all(3 <= r <= 13 or r == 1 for r in unique_ranks):
                        # 处理A的情况
                        if 1 in unique_ranks:
                            # A在飞机中，检查是否是J-Q-K-A
                            if unique_ranks == [1, 11, 12, 13]:
                                return ("飞机", 1)
                            else:
                                return None
                        else:
                            # 检查是否连续
                            if unique_ranks[-1] - unique_ranks[0] == len(unique_ranks) - 1:
                                return ("飞机", unique_ranks[-1])
        
        return None
    
    def _can_beat(self, cards: List[Card], last_cards: List[Card]) -> bool:
        """判断是否能压过上家的牌"""
        current_type = self._get_card_type(cards)
        last_type = self._get_card_type(last_cards)
        
        if current_type is None:
            return False
        
        # 王炸最大
        if current_type[0] == "王炸":
            return True
        
        # 炸弹可以压任何非炸弹牌型
        if current_type[0] == "炸弹":
            if last_type[0] == "炸弹":
                return current_type[1] > last_type[1]
            return True
        
        # 其他牌型必须类型相同且点数更大
        if current_type[0] != last_type[0]:
            return False
        
        if len(cards) != len(last_cards):
            return False
        
        return current_type[1] > last_type[1]
    
    def ai_play(self, ai_player: Player):
        """AI出牌逻辑"""
        played_cards = []
        
        # 简化的AI出牌：找到能出的最小牌
        if self.last_play is None:
            # 首次出牌，出最小的单张
            if ai_player.hand:
                card = min(ai_player.hand, key=lambda c: (c.rank if c.rank >= 3 else c.rank + 13))
                played_cards = [card]
                ai_player.hand.remove(card)
                self.last_play = played_cards.copy()
                self.last_player = ai_player
                self.pass_count = 0
                self.message = f"{ai_player.name} 出牌"
                
                # 保存出牌用于显示
                self.last_play_display = played_cards.copy()
                self.last_play_timer = time.time()
                
                if len(ai_player.hand) == 0:
                    self.end_game(ai_player)
                    return
        else:
            # 尝试找到能压过的牌
            found = False
            last_type = self._get_card_type(self.last_play)
            
            if last_type[0] == "单张":
                # 找比上家大的单张
                for card in sorted(ai_player.hand, key=lambda c: (c.rank if c.rank >= 3 else c.rank + 13)):
                    if card.rank > last_type[1]:
                        played_cards = [card]
                        ai_player.hand.remove(card)
                        self.last_play = played_cards.copy()
                        self.last_player = ai_player
                        self.pass_count = 0
                        found = True
                        self.message = f"{ai_player.name} 出牌"
                        
                        # 保存出牌用于显示
                        self.last_play_display = played_cards.copy()
                        self.last_play_timer = time.time()
                        
                        if len(ai_player.hand) == 0:
                            self.end_game(ai_player)
                            return
                        break
            
            if not found:
                # 不出
                self.pass_count += 1
                self.message = f"{ai_player.name} 不出"
                if self.pass_count >= 2:
                    self.last_play = None
                    self.last_player = None
                    self.pass_count = 0
                    self.last_play_display = []
        
        self.next_turn()
    
    def end_game(self, winner: Player):
        """游戏结束"""
        self.state = LandlordState.RESULT
        
        if winner == self.landlord:
            self.message = f"地主 {winner.name} 获胜！"
        else:
            self.message = f"农民 {winner.name} 获胜！"
        
        self.result_timer = time.time()
    
    def update(self, mouse_pos):
        self.back_button.update(mouse_pos)
        
        if self.state == LandlordState.BIDDING:
            current = self.all_players[self.current_player_index]
            
            if current == self.player:
                self.bid_1_button.update(mouse_pos)
                self.bid_2_button.update(mouse_pos)
                self.bid_3_button.update(mouse_pos)
                self.pass_bid_button.update(mouse_pos)
                
                self.bid_1_button.is_enabled = self.current_bid < 1
                self.bid_2_button.is_enabled = self.current_bid < 2
                self.bid_3_button.is_enabled = self.current_bid < 3
            else:
                # AI叫地主（添加延迟）
                if not self.waiting_for_ai:
                    self.waiting_for_ai = True
                    self.ai_action_timer = time.time()
                elif time.time() - self.ai_action_timer >= self.ai_action_delay:
                    self.ai_bid(current)
                    self.waiting_for_ai = False
        
        elif self.state == LandlordState.PLAYING:
            current = self.all_players[self.current_player_index]
            
            if current == self.player:
                self.play_button.update(mouse_pos)
                self.pass_button.update(mouse_pos)
                self.hint_button.update(mouse_pos)
                
                self.play_button.is_enabled = len(self.selected_cards) > 0
                self.pass_button.is_enabled = self.last_player != current
                self.waiting_for_ai = False
            else:
                # AI出牌（添加延迟让玩家看到）
                if not self.waiting_for_ai:
                    self.waiting_for_ai = True
                    self.ai_action_timer = time.time()
                elif time.time() - self.ai_action_timer >= self.ai_action_delay:
                    self.ai_play(current)
                    self.waiting_for_ai = False
        
        elif self.state == LandlordState.RESULT:
            self.next_button.update(mouse_pos)
        
        # 更新卡牌位置
        for p in self.all_players:
            for card in p.hand:
                card.update_position()
        for card in self.landlord_cards:
            card.update_position()
    
    def handle_event(self, event) -> Optional[GameState]:
        if self.back_button.is_clicked(event):
            return GameState.GAME_SELECT
        
        if self.state == LandlordState.BIDDING:
            current = self.all_players[self.current_player_index]
            if current == self.player:
                if self.bid_1_button.is_clicked(event):
                    self.handle_bidding(1)
                elif self.bid_2_button.is_clicked(event):
                    self.handle_bidding(2)
                elif self.bid_3_button.is_clicked(event):
                    self.handle_bidding(3)
                elif self.pass_bid_button.is_clicked(event):
                    self.handle_bidding(0)
        
        elif self.state == LandlordState.PLAYING:
            current = self.all_players[self.current_player_index]
            
            if current == self.player:
                # 点击手牌选择
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for card in self.player.hand:
                        card_rect = pygame.Rect(card.x, card.y, CARD_WIDTH, CARD_HEIGHT)
                        if card_rect.collidepoint(event.pos):
                            self.toggle_card_selection(card)
                            break
                
                if self.play_button.is_clicked(event):
                    self.play_cards()
                elif self.pass_button.is_clicked(event):
                    self.pass_turn()
                elif self.hint_button.is_clicked(event):
                    self.get_hint()
        
        elif self.state == LandlordState.RESULT:
            if self.next_button.is_clicked(event):
                self.start_new_round()
        
        return None
    
    def draw(self):
        self.screen.fill(COLORS['background'])
        
        # 绘制牌桌
        table_rect = pygame.Rect(100, 120, SCREEN_WIDTH - 200, SCREEN_HEIGHT - 280)
        pygame.draw.rect(self.screen, COLORS['table_green'], table_rect, border_radius=20)
        pygame.draw.rect(self.screen, COLORS['table_border'], table_rect, 5, border_radius=20)
        
        try:
            title_font = pygame.font.SysFont('simhei', 36)
            info_font = pygame.font.SysFont('simhei', 24)
            small_font = pygame.font.SysFont('simhei', 18)
        except:
            title_font = pygame.font.Font(None, 36)
            info_font = pygame.font.Font(None, 24)
            small_font = pygame.font.Font(None, 18)
        
        # 标题
        title = title_font.render("斗地主", True, COLORS['gold'])
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 20))
        
        # 绘制地主牌
        if self.state == LandlordState.BIDDING or (self.state == LandlordState.PLAYING and self.landlord):
            for card in self.landlord_cards:
                CardRenderer.draw_card(self.screen, card)
        
        # 绘制玩家信息和手牌
        self._draw_player_area(self.player, SCREEN_HEIGHT - 220, info_font, is_landlord=(self.player == self.landlord))
        self._draw_player_area(self.ai1, 150, small_font, is_landlord=(self.ai1 == self.landlord), is_left=True)
        self._draw_player_area(self.ai2, 150, small_font, is_landlord=(self.ai2 == self.landlord), is_right=True)
        
        # 绘制手牌
        for p in self.all_players:
            for card in p.hand:
                CardRenderer.draw_card(self.screen, card)
        
        # 绘制上次出的牌（在中央显示）
        if self.last_play_display and time.time() - self.last_play_timer < 3.0:
            center_x = SCREEN_WIDTH // 2
            center_y = SCREEN_HEIGHT // 2
            num_cards = len(self.last_play_display)
            start_x = center_x - (num_cards * 45) // 2
            
            # 绘制背景框
            bg_width = num_cards * 45 + 40
            bg_rect = pygame.Rect(start_x - 20, center_y - 80, bg_width, 160)
            pygame.draw.rect(self.screen, (0, 0, 0, 150), bg_rect, border_radius=10)
            pygame.draw.rect(self.screen, COLORS['gold'], bg_rect, 3, border_radius=10)
            
            # 绘制标签
            label_text = small_font.render("上次出牌", True, COLORS['gold'])
            label_rect = label_text.get_rect(center=(center_x, center_y - 100))
            self.screen.blit(label_text, label_rect)
            
            # 绘制卡牌
            for i, card in enumerate(self.last_play_display):
                temp_card = Card(card.suit, card.rank, face_up=True)
                CardRenderer.draw_card(self.screen, temp_card, start_x + i * 45, center_y - 60)
        
        # 绘制消息
        if self.message:
            msg_surface = info_font.render(self.message, True, COLORS['gold'])
            msg_rect = msg_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 100))
            bg_rect = msg_rect.inflate(40, 20)
            pygame.draw.rect(self.screen, COLORS['dark_gray'], bg_rect, border_radius=10)
            pygame.draw.rect(self.screen, COLORS['gold'], bg_rect, 2, border_radius=10)
            self.screen.blit(msg_surface, msg_rect)
        
        # 绘制按钮
        self.back_button.draw(self.screen, info_font)
        
        if self.state == LandlordState.BIDDING:
            current = self.all_players[self.current_player_index]
            if current == self.player:
                self.bid_1_button.draw(self.screen, info_font)
                self.bid_2_button.draw(self.screen, info_font)
                self.bid_3_button.draw(self.screen, info_font)
                self.pass_bid_button.draw(self.screen, info_font)
        
        elif self.state == LandlordState.PLAYING:
            current = self.all_players[self.current_player_index]
            if current == self.player:
                self.play_button.draw(self.screen, info_font)
                self.pass_button.draw(self.screen, info_font)
                self.hint_button.draw(self.screen, info_font)
        
        elif self.state == LandlordState.RESULT:
            self.next_button.draw(self.screen, info_font)
    
    def _draw_player_area(self, player: Player, y: int, font, is_landlord: bool = False, is_left: bool = False, is_right: bool = False):
        """绘制玩家区域"""
        if is_left:
            x = 20
        elif is_right:
            x = SCREEN_WIDTH - 180
        else:
            x = SCREEN_WIDTH // 2 - 80
        
        width, height = 160, 60
        
        # 背景
        is_current = self.all_players[self.current_player_index] == player
        color = COLORS['gold'] if is_current else COLORS['dark_gray']
        bg_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.rect(bg_surface, (*color, 200), (0, 0, width, height), border_radius=8)
        pygame.draw.rect(bg_surface, COLORS['white'], (0, 0, width, height), 2, border_radius=8)
        self.screen.blit(bg_surface, (x, y))
        
        # 名字
        name_color = COLORS['black'] if is_current else COLORS['white']
        name_text = font.render(player.name, True, name_color)
        self.screen.blit(name_text, (x + 10, y + 8))
        
        # 地主标识
        if is_landlord:
            landlord_text = font.render("地主", True, COLORS['red'])
            self.screen.blit(landlord_text, (x + 100, y + 8))
        
        # 手牌数量
        card_count = font.render(f"剩余: {len(player.hand)}张", True, COLORS['white'])
        self.screen.blit(card_count, (x + 10, y + 35))


# ==================== 主游戏类 ====================
class PyPokerPro:
    """主游戏类"""
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("PyPoker Pro - 专业扑克游戏")
        self.clock = pygame.time.Clock()
        
        self.state = GameState.MAIN_MENU
        self.current_game = None
        self.ai_level = 2  # 默认中等难度
        self.running = True
        
        # 创建主菜单按钮
        self.create_menu_buttons()
        
        # 加载字体
        try:
            self.title_font = pygame.font.SysFont('simhei', 72)
            self.menu_font = pygame.font.SysFont('simhei', 32)
            self.info_font = pygame.font.SysFont('simhei', 24)
        except:
            self.title_font = pygame.font.Font(None, 72)
            self.menu_font = pygame.font.Font(None, 32)
            self.info_font = pygame.font.Font(None, 24)
        
        # 动画相关
        self.animation_cards = []
        self.create_background_cards()
    
    def create_menu_buttons(self):
        center_x = SCREEN_WIDTH // 2
        start_y = 300
        
        self.main_menu_buttons = {
            'start': Button(center_x - 100, start_y, 200, 50, "开始游戏"),
            'settings': Button(center_x - 100, start_y + 70, 200, 50, "游戏设置"),
            'rules': Button(center_x - 100, start_y + 140, 200, 50, "游戏规则"),
            'quit': Button(center_x - 100, start_y + 210, 200, 50, "退出游戏"),
        }
        
        self.game_select_buttons = {
            'blackjack': Button(center_x - 100, start_y, 200, 50, "21点 Blackjack"),
            'texas': Button(center_x - 100, start_y + 70, 200, 50, "德州扑克"),
            'three_card': Button(center_x - 100, start_y + 140, 200, 50, "炸金花"),
            'landlord': Button(center_x - 100, start_y + 210, 200, 50, "斗地主"),
            'back': Button(center_x - 100, start_y + 280, 200, 50, "返回主菜单"),
        }
        
        self.settings_buttons = {
            'easy': Button(center_x - 100, start_y, 200, 50, "简单 AI"),
            'medium': Button(center_x - 100, start_y + 70, 200, 50, "中等 AI"),
            'hard': Button(center_x - 100, start_y + 140, 200, 50, "困难 AI"),
            'back': Button(center_x - 100, start_y + 210, 200, 50, "返回"),
        }
        
        self.game_over_buttons = {
            'restart': Button(center_x - 100, start_y + 100, 200, 50, "重新开始"),
            'menu': Button(center_x - 100, start_y + 170, 200, 50, "返回主菜单"),
        }
    
    def create_background_cards(self):
        """创建背景装饰卡牌"""
        self.animation_cards = []
        for i in range(10):
            card = Card(
                suit=random.choice(['hearts', 'diamonds', 'clubs', 'spades']),
                rank=random.randint(1, 13),
                face_up=True
            )
            card.x = random.randint(0, SCREEN_WIDTH)
            card.y = random.randint(-CARD_HEIGHT, SCREEN_HEIGHT)
            card.angle = random.uniform(0, 360)
            self.animation_cards.append(card)
    
    def update_background_cards(self):
        """更新背景卡牌动画"""
        for card in self.animation_cards:
            card.y += 0.5
            card.angle += 0.2
            if card.y > SCREEN_HEIGHT:
                card.y = -CARD_HEIGHT
                card.x = random.randint(0, SCREEN_WIDTH)
    
    def run(self):
        while self.running:
            mouse_pos = pygame.mouse.get_pos()
            
            # 事件处理
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                else:
                    self.handle_event(event)
            
            # 更新
            self.update(mouse_pos)
            
            # 绘制
            self.draw()
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()
    
    def handle_event(self, event):
        if self.state == GameState.MAIN_MENU:
            for name, button in self.main_menu_buttons.items():
                if button.is_clicked(event):
                    if name == 'start':
                        self.state = GameState.GAME_SELECT
                    elif name == 'settings':
                        self.state = GameState.SETTINGS
                    elif name == 'rules':
                        self.state = GameState.RULES
                    elif name == 'quit':
                        self.running = False
        
        elif self.state == GameState.GAME_SELECT:
            for name, button in self.game_select_buttons.items():
                if button.is_clicked(event):
                    if name == 'blackjack':
                        self.current_game = BlackjackGame(self.screen, self.ai_level)
                        self.current_game.start_new_round()
                        self.state = GameState.BLACKJACK
                    elif name == 'texas':
                        self.current_game = TexasHoldemGame(self.screen, self.ai_level)
                        self.current_game.start_new_round()
                        self.state = GameState.TEXAS_HOLDEM
                    elif name == 'three_card':
                        self.current_game = ThreeCardGame(self.screen, self.ai_level)
                        self.current_game.start_new_round()
                        self.state = GameState.THREE_CARD
                    elif name == 'landlord':
                        self.current_game = LandlordGame(self.screen, self.ai_level)
                        self.current_game.start_new_round()
                        self.state = GameState.LANDLORD
                    elif name == 'back':
                        self.state = GameState.MAIN_MENU
        
        elif self.state == GameState.SETTINGS:
            for name, button in self.settings_buttons.items():
                if button.is_clicked(event):
                    if name == 'easy':
                        self.ai_level = 1
                    elif name == 'medium':
                        self.ai_level = 2
                    elif name == 'hard':
                        self.ai_level = 3
                    elif name == 'back':
                        self.state = GameState.MAIN_MENU
        
        elif self.state == GameState.RULES:
            if event.type == pygame.KEYDOWN or event.type == pygame.MOUSEBUTTONDOWN:
                self.state = GameState.MAIN_MENU
        
        elif self.state in [GameState.BLACKJACK, GameState.TEXAS_HOLDEM, GameState.THREE_CARD, GameState.LANDLORD]:
            if self.current_game:
                new_state = self.current_game.handle_event(event)
                if new_state:
                    if new_state == GameState.GAME_OVER:
                        self.state = GameState.GAME_OVER
                    else:
                        self.state = new_state
                        self.current_game = None
        
        elif self.state == GameState.GAME_OVER:
            for name, button in self.game_over_buttons.items():
                if button.is_clicked(event):
                    if name == 'restart':
                        self.state = GameState.GAME_SELECT
                    elif name == 'menu':
                        self.state = GameState.MAIN_MENU
    
    def update(self, mouse_pos):
        self.update_background_cards()
        
        if self.state == GameState.MAIN_MENU:
            for button in self.main_menu_buttons.values():
                button.update(mouse_pos)
        
        elif self.state == GameState.GAME_SELECT:
            for button in self.game_select_buttons.values():
                button.update(mouse_pos)
        
        elif self.state == GameState.SETTINGS:
            for name, button in self.settings_buttons.items():
                button.update(mouse_pos)
                # 高亮当前选择
                if (name == 'easy' and self.ai_level == 1) or \
                   (name == 'medium' and self.ai_level == 2) or \
                   (name == 'hard' and self.ai_level == 3):
                    button.color = COLORS['gold']
                else:
                    button.color = COLORS['button']
        
        elif self.state in [GameState.BLACKJACK, GameState.TEXAS_HOLDEM, GameState.THREE_CARD, GameState.LANDLORD]:
            if self.current_game:
                self.current_game.update(mouse_pos)
        
        elif self.state == GameState.GAME_OVER:
            for button in self.game_over_buttons.values():
                button.update(mouse_pos)
    
    def draw(self):
        if self.state == GameState.MAIN_MENU:
            self.draw_main_menu()
        elif self.state == GameState.GAME_SELECT:
            self.draw_game_select()
        elif self.state == GameState.SETTINGS:
            self.draw_settings()
        elif self.state == GameState.RULES:
            self.draw_rules()
        elif self.state in [GameState.BLACKJACK, GameState.TEXAS_HOLDEM, GameState.THREE_CARD, GameState.LANDLORD]:
            if self.current_game:
                self.current_game.draw()
        elif self.state == GameState.GAME_OVER:
            self.draw_game_over()
    
    def draw_background(self):
        """绘制背景"""
        self.screen.fill(COLORS['background'])
        
        # 绘制渐变效果
        for y in range(SCREEN_HEIGHT):
            alpha = int(20 + (y / SCREEN_HEIGHT) * 30)
            pygame.draw.line(self.screen, (alpha, alpha + 20, alpha), 
                           (0, y), (SCREEN_WIDTH, y))
        
        # 绘制飘落的卡牌
        for card in self.animation_cards:
            # 创建旋转的卡牌
            card_surface = pygame.Surface((CARD_WIDTH, CARD_HEIGHT), pygame.SRCALPHA)
            card_surface.set_alpha(50)
            CardRenderer.draw_card(card_surface, card, 0, 0)
            
            rotated = pygame.transform.rotate(card_surface, card.angle)
            rect = rotated.get_rect(center=(int(card.x), int(card.y)))
            self.screen.blit(rotated, rect)
    
    def draw_main_menu(self):
        self.draw_background()
        
        # 标题
        title = self.title_font.render("PyPoker Pro", True, COLORS['gold'])
        title_shadow = self.title_font.render("PyPoker Pro", True, COLORS['dark_gray'])
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 150))
        
        self.screen.blit(title_shadow, (title_rect.x + 3, title_rect.y + 3))
        self.screen.blit(title, title_rect)
        
        # 副标题
        subtitle = self.menu_font.render("专业扑克牌游戏", True, COLORS['white'])
        subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH // 2, 220))
        self.screen.blit(subtitle, subtitle_rect)
        
        # 按钮
        for button in self.main_menu_buttons.values():
            button.draw(self.screen, self.menu_font)
        
        # 版权信息
        copyright_text = self.info_font.render("© 2024 PyPoker Pro", True, COLORS['gray'])
        self.screen.blit(copyright_text, (SCREEN_WIDTH // 2 - 70, SCREEN_HEIGHT - 40))
    
    def draw_game_select(self):
        self.draw_background()
        
        title = self.title_font.render("选择游戏", True, COLORS['gold'])
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 150))
        self.screen.blit(title, title_rect)
        
        # 游戏介绍
        descriptions = {
            'blackjack': "21点 - 经典对庄家游戏，目标是获得接近21点的牌",
            'texas': "德州扑克 - 世界最流行的扑克游戏",
            'three_card': "炸金花 - 中国传统三张牌比大小游戏",
        }
        
        for button in self.game_select_buttons.values():
            button.draw(self.screen, self.menu_font)
    
    def draw_settings(self):
        self.draw_background()
        
        title = self.title_font.render("游戏设置", True, COLORS['gold'])
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 150))
        self.screen.blit(title, title_rect)
        
        # AI难度说明
        subtitle = self.menu_font.render("选择 AI 难度", True, COLORS['white'])
        subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH // 2, 250))
        self.screen.blit(subtitle, subtitle_rect)
        
        for button in self.settings_buttons.values():
            button.draw(self.screen, self.menu_font)
        
        # 难度说明
        level_descriptions = {
            1: "简单 - AI随机行动，适合新手",
            2: "中等 - AI有基础策略，有一定挑战",
            3: "困难 - AI使用高级策略，非常有挑战性"
        }
        
        desc = self.info_font.render(level_descriptions.get(self.ai_level, ""), 
                                     True, COLORS['white'])
        desc_rect = desc.get_rect(center=(SCREEN_WIDTH // 2, 550))
        self.screen.blit(desc, desc_rect)
    
    def draw_rules(self):
        self.draw_background()
        
        title = self.title_font.render("游戏规则", True, COLORS['gold'])
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 80))
        self.screen.blit(title, title_rect)
        
        rules = [
            "【21点 Blackjack】",
            "• 目标：获得尽可能接近21点的牌，但不能超过21点",
            "• A可以算作1点或11点，JQK都算10点",
            "",
            "【德州扑克 Texas Hold'em】",
            "• 每人发2张底牌，配合5张公共牌组成最佳牌型",
            "• 牌型：皇家同花顺 > 同花顺 > 四条 > 葫芦 > 同花 > 顺子",
            "",
            "【炸金花 Three Card Poker】",
            "• 每人发3张牌，比较牌型大小",
            "• 牌型：豹子 > 同花顺 > 同花 > 顺子 > 对子 > 高牌",
            "",
            "【斗地主 Landlord】",
            "• 三人游戏，一人当地主，其余两人为农民",
            "• 地主获得3张底牌，先出牌",
            "• 牌型：王炸 > 炸弹 > 单张/对子/三张/顺子/连对等",
            "• 地主先出完牌则地主胜，否则农民胜",
            "",
            "按任意键返回..."
        ]
        
        y = 150
        for rule in rules:
            if rule.startswith("【"):
                text = self.menu_font.render(rule, True, COLORS['gold'])
            else:
                text = self.info_font.render(rule, True, COLORS['white'])
            self.screen.blit(text, (150, y))
            y += 35
    
    def draw_game_over(self):
        self.draw_background()
        
        # Game Over 文字
        title = self.title_font.render("游戏结束", True, COLORS['red'])
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 200))
        self.screen.blit(title, title_rect)
        
        message = self.menu_font.render("你的筹码已用完！", True, COLORS['white'])
        message_rect = message.get_rect(center=(SCREEN_WIDTH // 2, 300))
        self.screen.blit(message, message_rect)
        
        for button in self.game_over_buttons.values():
            button.draw(self.screen, self.menu_font)


# ==================== 程序入口 ====================
if __name__ == "__main__":
    print("=" * 50)
    print("   PyPoker Pro - 专业扑克牌游戏")
    print("=" * 50)
    print("\n正在启动游戏...")
    print("如果窗口没有出现，请确保已安装 pygame:")
    print("  pip install pygame\n")
    
    try:
        game = PyPokerPro()
        game.run()
    except Exception as e:
        print(f"\n错误: {e}")
        print("\n请确保已安装 pygame: pip install pygame")
        input("按回车键退出...")
