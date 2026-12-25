/* Prices on this site are rendered into the page from data/prices.json and
   data/rates.json. There is no conversion here and no rate lookup: a page that
   needs a pound figure has one written from the stored Central Bank rate, and
   anything else would print a second, different figure beside it. */
(function () {
  var nodes = document.querySelectorAll('[data-usd]');
  for (var i = 0; i < nodes.length; i++) {
    var el = nodes[i];
    var usd = parseFloat(el.getAttribute('data-usd'));
    if (!isFinite(usd)) continue;
    if (el.querySelector('.site-price-egp,.site-price-egp-inline')) continue;
    // a price with no pound figure is left exactly as the page wrote it
  }
})();
