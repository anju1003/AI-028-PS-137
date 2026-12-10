"""One side of an order book.  OWNER: Alvin V Tharian

Data structure (this is the answer to 'how is loss of time priority implemented?'):
    levels : dict  price -> OrderedDict[order_id -> Order]
    heap   : min-heap of price keys (negated for the buy side) -> O(log n) best price

Inside a price level the OrderedDict's insertion order IS the time priority queue.
Losing priority == pop the order from its level and insert it again at the tail
(`requeue`) or into the tail of another level (`remove` + `add`).  Keeping priority
(quantity decrease) == mutate the Order object in place, never touch the queue.
"""
from __future__ import annotations
import heapq
from collections import OrderedDict


class BookSide:
    def __init__(self, is_buy: bool):
        self.is_buy = is_buy
        self.levels: dict = {}
        self._heap: list = []

    def _key(self, price):
        return -price if self.is_buy else price

    def add(self, order):
        level = self.levels.get(order.price)
        if level is None:
            level = self.levels[order.price] = OrderedDict()
            heapq.heappush(self._heap, self._key(order.price))
        level[order.order_id] = order          # appended at the TAIL = lowest time priority
        order.in_book = True

    def remove(self, order):
        level = self.levels.get(order.price)
        if level is not None and order.order_id in level:
            del level[order.order_id]
            if not level:
                del self.levels[order.price]   # heap entry is cleaned lazily
        order.in_book = False

    def requeue(self, order):
        """Send an order to the back of the queue at its current price."""
        self.levels[order.price].move_to_end(order.order_id)

    def best_price(self):
        while self._heap:
            price = self._heap[0] * (-1 if self.is_buy else 1)
            if price in self.levels:
                return price
            heapq.heappop(self._heap)
        return None

    def first_order(self, price):
        return next(iter(self.levels[price].values()))

    def is_empty(self):
        return self.best_price() is None

    def depth(self):
        """[(price, visible_qty, order_count)] best price first."""
        out = []
        for price in sorted(self.levels, reverse=self.is_buy):
            orders = self.levels[price].values()
            out.append((price, sum(o.visible_rem for o in orders), len(orders)))
        return out
