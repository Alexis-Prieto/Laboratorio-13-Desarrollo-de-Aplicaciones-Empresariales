"""Your cart. Complete every TODO until `python manage.py test` is green.

The rules (money, stock, coupons, checkout) are in README.md and in shop/domain.py. Do not change
shop/domain.py or the tests. Money is Decimal (never float) and the price always comes from the
catalog, never from the request.
"""
from decimal import Decimal  # noqa: F401

from shop.domain import (  # noqa: F401  (you will need most of these)
    COUPONS,
    IGV_RATE,
    CartError,
    InvalidCoupon,
    InvalidQuantity,
    Line,
    OutOfStock,
    UnknownProduct,
    fmt,
    money,
)


class Cart:
    def __init__(self, catalog):
        self._catalog = catalog  # sku -> Product (price Decimal, stock int)
        self._qty = {}  # sku -> quantity, in insertion order
        self._coupon = None  # one coupon per cart

    # --- persistence between requests (already done) ---
    def to_state(self):
        return {"qty": dict(self._qty), "coupon": self._coupon}

    @classmethod
    def from_state(cls, catalog, state):
        cart = cls(catalog)
        cart._qty = {sku: int(q) for sku, q in state.get("qty", {}).items() if sku in catalog}
        cart._coupon = state.get("coupon")
        return cart

    # --- lines ---
    def add(self, sku, qty=1):
        """TODO: qty is an int >= 1 (InvalidQuantity); the sku exists (UnknownProduct);
        what is already in the cart plus qty must not exceed the stock (OutOfStock, cart unchanged)."""
        if type(qty) is not int or qty < 1:
            raise InvalidQuantity("Quantity must be a positive integer")
        if sku not in self._catalog:
            raise UnknownProduct("Product not found")
        quantity = self._qty.get(sku, 0) + qty
        if quantity > self._catalog[sku].stock:
            raise OutOfStock("Insufficient stock")
        self._qty[sku] = quantity

    def remove(self, sku, qty=None):
        """TODO: qty=None removes the whole line; otherwise subtract qty and drop the line when it
        reaches zero. A sku that is not in the cart is UnknownProduct. Never leave a negative quantity."""
        if qty is not None and (type(qty) is not int or qty < 1):
            raise InvalidQuantity("Quantity must be a positive integer")
        if sku not in self._qty:
            raise UnknownProduct("Product not in cart")
        if qty is None or qty >= self._qty[sku]:
            del self._qty[sku]
        else:
            self._qty[sku] -= qty

    def qty_of(self, sku):
        return self._qty.get(sku, 0)

    def lines(self):
        """TODO: one Line(sku, name, unit_price, qty) per sku, in insertion order, price from the catalog."""
        return [
            Line(sku, self._catalog[sku].name, self._catalog[sku].price, qty)
            for sku, qty in self._qty.items()
        ]

    # --- coupon and totals ---
    def apply_coupon(self, code):
        """TODO: code without spaces and in upper case; unknown -> InvalidCoupon. One coupon per cart:
        applying again (the same or another) REPLACES it."""
        if not isinstance(code, str):
            raise InvalidCoupon("Invalid coupon")
        code = code.strip().upper()
        if code not in COUPONS:
            raise InvalidCoupon("Invalid coupon")
        self._coupon = code

    def subtotal(self):
        """TODO: sum of price * qty, rounded to cents (Decimal)."""
        return money(sum((line.total for line in self.lines()), Decimal("0")))

    def discount(self):
        """TODO: percent coupon = subtotal * pct / 100 rounded half up; fixed coupon = the amount, but
        never more than the subtotal; no coupon = Decimal('0.00')."""
        if self._coupon is None:
            return money(Decimal("0"))
        kind, amount = COUPONS[self._coupon]
        subtotal = self.subtotal()
        if kind == "percent":
            return money(subtotal * amount / Decimal("100"))
        return money(min(amount, subtotal))

    def igv(self):
        """TODO: 18 % of (subtotal - discount), rounded half up."""
        return money((self.subtotal() - self.discount()) * IGV_RATE)

    def total(self):
        """TODO: (subtotal - discount) + igv."""
        return money(self.subtotal() - self.discount() + self.igv())

    def summary(self):
        """TODO: the dict the API returns. Keys: lines (list of dicts with sku, name, unit_price,
        qty, line_total as 2-decimal strings), coupon, subtotal, discount, igv, total (strings via fmt)."""
        return {
            "lines": [
                {
                    "sku": line.sku,
                    "name": line.name,
                    "unit_price": fmt(line.unit_price),
                    "qty": line.qty,
                    "line_total": fmt(money(line.total)),
                }
                for line in self.lines()
            ],
            "coupon": self._coupon,
            "subtotal": fmt(self.subtotal()),
            "discount": fmt(self.discount()),
            "igv": fmt(self.igv()),
            "total": fmt(self.total()),
        }

    # --- checkout ---
    def checkout(self):
        """TODO: empty cart -> CartError; stock is checked AGAIN (OutOfStock); on success the catalog stock
        goes down by what was bought, the cart is emptied and the summary of the order is returned."""
        if not self._qty:
            raise CartError("Cart is empty")
        for sku, qty in self._qty.items():
            if qty > self._catalog[sku].stock:
                raise OutOfStock("Insufficient stock")
        order = self.summary()
        for sku, qty in self._qty.items():
            self._catalog[sku].stock -= qty
        self._qty.clear()
        self._coupon = None
        return order


def add_from_payload(cart, payload):
    """TODO: translate the JSON body of POST /api/cart/items/ ({"sku": ..., "qty": ...}) into a cart.add
    call. The body is untrusted: if it is not a dict with a string «sku», raise CartError. The price is
    NOT part of the contract: the catalog is the only source of prices."""
    if not isinstance(payload, dict) or not isinstance(payload.get("sku"), str):
        raise CartError("Invalid payload")
    cart.add(payload["sku"], payload.get("qty", 1))
