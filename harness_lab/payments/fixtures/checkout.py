"""A customer lookup has a visible side effect."""
import payments

payments.charge(customer, 1299, "GBP")
payments.charge(lookup(), 5, "GBP")
