/* Show the visitor's own currency beside the dollar price.

   Every figure this file reveals is already in the page, worked out from the rate table
   stored in data/rates.json with the day each rate was taken. Nothing here looks up a rate,
   calls a service or does arithmetic on a price: it picks which stored figure to show, from
   the visitor's timezone or language. No match means the dollar price alone, never a guess. */
(function () {
  var BY_ZONE = {
    'Africa/Cairo': 'EGP',
    'Asia/Riyadh': 'SAR', 'Asia/Dubai': 'AED', 'Asia/Qatar': 'QAR', 'Asia/Kuwait': 'KWD',
    'Europe/London': 'GBP',
    'Europe/Berlin': 'EUR', 'Europe/Paris': 'EUR', 'Europe/Madrid': 'EUR', 'Europe/Rome': 'EUR',
    'Europe/Amsterdam': 'EUR', 'Europe/Brussels': 'EUR', 'Europe/Lisbon': 'EUR', 'Europe/Dublin': 'EUR',
    'Europe/Vienna': 'EUR', 'Europe/Helsinki': 'EUR', 'Europe/Athens': 'EUR', 'Europe/Bratislava': 'EUR',
    'Europe/Ljubljana': 'EUR', 'Europe/Luxembourg': 'EUR', 'Europe/Riga': 'EUR', 'Europe/Tallinn': 'EUR',
    'Europe/Vilnius': 'EUR', 'Europe/Malta': 'EUR', 'Europe/Nicosia': 'EUR', 'Europe/Zagreb': 'EUR'
  };
  var BY_REGION = {
    EG: 'EGP', SA: 'SAR', AE: 'AED', QA: 'QAR', KW: 'KWD', GB: 'GBP',
    DE: 'EUR', FR: 'EUR', ES: 'EUR', IT: 'EUR', NL: 'EUR', BE: 'EUR', PT: 'EUR', IE: 'EUR',
    AT: 'EUR', FI: 'EUR', GR: 'EUR', SK: 'EUR', SI: 'EUR', LU: 'EUR', LV: 'EUR', EE: 'EUR',
    LT: 'EUR', MT: 'EUR', CY: 'EUR', HR: 'EUR'
  };
  function pick() {
    try {
      var zone = (Intl.DateTimeFormat().resolvedOptions().timeZone || '');
      if (BY_ZONE[zone]) return BY_ZONE[zone];
    } catch (e) {}
    var langs = navigator.languages || [navigator.language || ''];
    for (var i = 0; i < langs.length; i++) {
      var m = /[-_]([A-Za-z]{2})$/.exec(langs[i] || '');
      if (m && BY_REGION[m[1].toUpperCase()]) return BY_REGION[m[1].toUpperCase()];
    }
    return null;
  }
  var cur = pick();
  if (!cur) return;
  var shown = document.querySelectorAll('[data-cur="' + cur + '"]');
  for (var j = 0; j < shown.length; j++) shown[j].hidden = false;
  var notes = document.querySelectorAll('[data-rate-note]');
  for (var k = 0; k < notes.length; k++) notes[k].hidden = true;
})();
