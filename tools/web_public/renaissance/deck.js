/* RETIRED 12-18: Home is the 5 plain cards (home.html + home5.js); the Deck card stack is gone. This stub stays for one reason: a phone
 * that still opens the OLD Home from a copy saved before the update asks for deck.js (and deck.css, which is gone, so that page draws
 * unstyled: the owner saw it 12-18 12:51 AM). This file sends such a page once to the current Home, straight from the site (?t= is never
 * answered from a saved copy). The current Home never loads it. */
try {
  if (!document.getElementById('h5list') && !sessionStorage.getItem('ren.deck.gone')) {
    sessionStorage.setItem('ren.deck.gone', '1');
    location.replace('home.html?t=' + Date.now());
  }
} catch (e) { /* storage blocked: stay */ }
