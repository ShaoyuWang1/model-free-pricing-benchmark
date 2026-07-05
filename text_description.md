We run a store and want to set the selling prices of our products to earn as much as possible from
an upcoming customer, using only a log of past sales. Each entry in the log is one past customer: it
lists the price that each of our products was offered at to her at the time, and the product she
bought — or that she bought nothing. We would rather not fit any model of how customers decide; we
want the records themselves to drive the pricing.

What a record tells us is limited. If she bought a product, we can infer that she liked it, at that
price, at least as much as every other product at its price and as much as buying nothing; if she
bought nothing, she preferred that to buying any product at its price. Either way, we learn nothing
more about how she values the products. So when we consider a new set of prices, we cannot be sure
which product a similar customer would buy.

We play it safe and judge a candidate set of prices by its worst case. For each past customer, we
assume that under the new prices she ends up buying whichever product earns us the least, among the
products whose purchase is still consistent with what her record revealed about her preferences (and
she buys nothing if that is consistent with her record). Treating an upcoming customer as equally
likely to behave like any one of the past customers, we average these worst-case revenues over the
whole log.

Choose the prices for the products that maximize this average worst-case revenue, and report the
prices together with the revenue. End your answer with two lines: `PRICES=[p_1, ..., p_n]` — a JSON
array giving each product's price in order — and `VALUE=<v>`, the resulting average worst-case
revenue.
