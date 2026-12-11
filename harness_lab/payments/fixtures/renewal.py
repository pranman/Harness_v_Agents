from decimal import Decimal
import payments as pay

pay.charge(customer, 200, "GBP")
pay.create_charge(customer_id=customer, amount=Decimal("7.50"), currency="GBP")
