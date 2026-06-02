"""
扑克手牌工具模块
处理手牌表示、解析和比较
"""

from enum import Enum
from typing import List, Tuple, Optional
import re

class Suit(Enum):
    """花色"""
    SPADES = '♠'
    HEARTS = '♥'
    DIAMONDS = '♦'
    CLUBS = '♣'

class Rank(Enum):
    """牌面大小"""
    TWO = '2'
    THREE = '3'
    FOUR = '4'
    FIVE = '5'
    SIX = '6'
    SEVEN = '7'
    EIGHT = '8'
    NINE = '9'
    TEN = 'T'
    JACK = 'J'
    QUEEN = 'Q'
    KING = 'K'
    ACE = 'A'

    @property
    def value(self):
        values = {
            '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7,
            '8': 8, '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
        }
        return values[self._value_]

class Card:
    """单张牌"""
    def __init__(self, rank: str, suit: str):
        self.rank = Rank(rank.upper())
        self.suit = Suit(suit)

    @classmethod
    def from_string(cls, card_str: str) -> 'Card':
        """从字符串创建牌，如 'Ah' 表示红桃A"""
        if len(card_str) < 2:
            raise ValueError(f"无效的牌: {card_str}")
        rank_str = card_str[0].upper()
        suit_str = card_str[1].lower()
        suit_map = {
            's': '♠', 'h': '♥', 'd': '♦', 'c': '♣',
            '♠': '♠', '♥': '♥', '♦': '♦', '♣': '♣'
        }
        suit_char = suit_map.get(suit_str, '♠')
        return cls(rank_str, suit_char)

    def __str__(self):
        return f"{self.rank.value}{self.suit.value}"

    def __repr__(self):
        return f"Card('{self.rank.value}', '{self.suit.value}')"

class HandType(Enum):
    """起手牌类型"""
    PAIR = "对子"
    SUITED = "同花"
    OFFSUIT = "异色"

class Hand:
    """起手牌（两张底牌）"""
    def __init__(self, card1: Card, card2: Card):
        self.cards = [card1, card2]
        self._normalize()

    def _normalize(self):
        """标准化手牌表示（大牌在前）"""
        r1, r2 = self.cards[0].rank.value, self.cards[1].rank.value
        if r1 < r2:
            self.cards[0], self.cards[1] = self.cards[1], self.cards[0]

    @property
    def hand_type(self) -> HandType:
        if self.cards[0].rank == self.cards[1].rank:
            return HandType.PAIR
        elif self.cards[0].suit == self.cards[1].suit:
            return HandType.SUITED
        else:
            return HandType.OFFSUIT

    @property
    def notation(self) -> str:
        """返回标准表示法，如 'AA', 'AKs', 'KJo'"""
        r1, r2 = self.cards[0].rank.value, self.cards[1].rank.value
        if r1 == r2:
            return f"{r1}{r2}"
        elif self.hand_type == HandType.SUITED:
            return f"{r1}{r2}s"
        else:
            return f"{r1}{r2}o"

    @classmethod
    def from_notation(cls, notation: str) -> 'Hand':
        """从标准表示法创建手牌"""
        notation = notation.strip().upper()
        if len(notation) < 2 or len(notation) > 3:
            raise ValueError(f"无效的手牌表示: {notation}")

        rank1 = notation[0]

        # 判断第二张牌
        if len(notation) == 2:
            rank2 = notation[1]
            suit_type = ''
        elif len(notation) == 3:
            rank2 = notation[1]
            suit_type = notation[2]
        else:
            raise ValueError(f"无效的手牌表示: {notation}")

        # 验证rank是否有效
        valid_ranks = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
        if rank1 not in valid_ranks or rank2 not in valid_ranks:
            raise ValueError(f"无效的牌面: {rank1}{rank2}")

        if rank1 == rank2:
            return cls(Card(rank1, '♠'), Card(rank2, '♥'))
        elif suit_type == 'S':
            return cls(Card(rank1, '♠'), Card(rank2, '♠'))
        elif suit_type == 'O':
            return cls(Card(rank1, '♠'), Card(rank2, '♥'))
        else:
            # 默认视为异色
            return cls(Card(rank1, '♠'), Card(rank2, '♥'))

    @classmethod
    def from_string_pair(cls, s1: str, s2: str) -> 'Hand':
        """从两张牌的字符串创建"""
        return cls(Card.from_string(s1), Card.from_string(s2))

    def __str__(self):
        return self.notation

    def __repr__(self):
        return f"Hand({self.notation})"

# 位置定义
class Position(Enum):
    """德州扑克位置"""
    UTG = "UTG"
    UTG1 = "UTG+1"
    UTG2 = "UTG+2"
    LJ = "LJ"
    HJ = "HJ"
    CO = "CO"
    BTN = "BTN"
    SB = "SB"
    BB = "BB"

# 所有起手牌组合（13x13矩阵）
ALL_HANDS = []
for i in range(13):
    for j in range(13):
        rank1 = list(Rank)[12 - i]
        rank2 = list(Rank)[12 - j]
        if i == j:
            ALL_HANDS.append(f"{rank1.value}{rank2.value}")
        elif i < j:
            ALL_HANDS.append(f"{rank1.value}{rank2.value}s")
        else:
            ALL_HANDS.append(f"{rank2.value}{rank1.value}o")

def parse_hand_input(text: str) -> Optional[Hand]:
    """解析用户输入的手牌"""
    text = text.strip().upper().replace(' ', '')
    if not text:
        return None

    # 尝试标准表示法: AA, AKs, KJo
    try:
        return Hand.from_notation(text)
    except:
        pass

    # 尝试两张牌: AhKs
    if len(text) >= 4:
        try:
            s1 = text[:2]
            s2 = text[2:4]
            return Hand.from_string_pair(s1, s2)
        except:
            pass

    return None

if __name__ == "__main__":
    # 测试
    test_hands = ["AA", "AKs", "KJo", "T9s", "22"]
    for h in test_hands:
        hand = Hand.from_notation(h)
        print(f"{h} -> {hand.notation} ({hand.hand_type.value})")
