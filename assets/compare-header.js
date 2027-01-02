/* Keep the compare-table header just below the sticky site header on a phone. */
(function () {
  var head = document.querySelector('.site-header');
  if (!head) return;
  function place() {
    var h = Math.round(head.getBoundingClientRect().height);
    document.documentElement.style.setProperty('--compare-sticky-top', h + 'px');
  }
  place();
  window.addEventListener('resize', place);
  window.addEventListener('load', place);
})();
