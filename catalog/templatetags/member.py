"""회원가 계산과 할인율 읽기를 한 곳에 둔다.

상품 목록 표의 회원가 칸은 템플릿 필터로, 상세 · 장바구니 · 주문 화면과 헤더 배너는
아래 함수를 불러 쓴다. 할인율 설정을 읽는 곳은 이 파일의 `discount_rate` 하나뿐이다.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}
"""

from django import template
from django.conf import settings

register = template.Library()


def discount_rate(tier):
    """회원 등급의 할인율(%)을 운영 설정에서 읽는다. 설정에 없는 등급은 할인이 없다(0)."""
    return settings.MEMBER_DISCOUNT_RATES.get(tier, 0)


def unit_price(price, tier):
    """정가와 회원 등급으로 화면에 보일 단가(원)를 계산한다.

    할인이 없으면 정가 그대로다. 할인이 있으면 정가에서 할인율만큼 깎고 10원 미만을 버린다.
    """
    rate = discount_rate(tier)
    if rate == 0:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10  # 10원 미만 버림


@register.filter
def member_price(price, tier):
    """정가와 회원 등급으로 목록에 보일 회원가(원)를 계산한다."""
    return unit_price(price, tier)
