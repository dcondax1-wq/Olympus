# JARVIS and the apps on an iPhone (team PHONE, 2027-01-01)

What an iPhone lets a web page do, where that is written, and what each app takes from a link. Checked against the sources on 2027-01-01. Nothing here was tried on a real iPhone yet.

## What a page can and cannot do

| On the iPhone | So JARVIS does | Source |
|---|---|---|
| After a fresh tap, a maker's https link opens the app, no question. App missing: the web page comes up | That link first, wherever the maker's own link file names the path | [Apple forum](https://developer.apple.com/forums/thread/779457), [firt.dev](https://firt.dev/notes/pwa-ios/) |
| A private address (`spotify:`) also needs a fresh tap, and iOS asks "Open in ...?" each time. App missing: "address is invalid" | Only where no https form is proven; then a second button, "On the web", follows | [Apple forum](https://developer.apple.com/forums/thread/747921) |
| No fresh tap (he spoke, or an answer took long): no app opens | One big real button stands there. JARVIS never says "opening" | [WebKit source](https://github.com/WebKit/WebKit/blob/main/Source/WebCore/dom/UserGestureIndicator.h) |
| The page never learns whether the app opened or a shortcut ran | He says "asking your phone", never "done" | the same |
| Siri opens the page in Safari, never in the app on the Home Screen, and the two share no storage | The Siri page says so; his key and notes have to be set once in Safari too | [WebKit bug 181849](https://bugs.webkit.org/show_bug.cgi?id=181849) |
| A page cannot flip a setting, set an alarm, ring or send | One shortcut each, made once by him (`recipes.js`) | [Apple, run a shortcut from a URL](https://support.apple.com/guide/shortcuts/run-a-shortcut-from-a-url-apd624386f42/ios) |
| Since iOS 27, "New Shortcut" first shows "Describe a Shortcut" on newer phones | The page gives both ways: tap the actions, or paste one sentence | [Apple, what's new](https://support.apple.com/en-us/149045) |

Addresses used for Shortcuts: `shortcuts://`, `shortcuts://create-shortcut`, `shortcuts://open-shortcut?name=`, `shortcuts://run-shortcut?name=&input=text&text=` ([Apple](https://support.apple.com/guide/shortcuts/open-create-and-run-a-shortcut-apda283236d7/ios)).

## Siri's door

`renaissance/more.html#k=<his code>&say=<his words>`. What stands after `#` never leaves the phone. The code is made on his phone by the Siri page. A link without his code, or with another one, only lays the words in the field and waits for his tap: a link somebody sends him can never act in his name.

## The files

`list.js` every app (three data files) | `parse.js` the strict reader | `loose.js` the same wish in looser words | `slots.js` the app's name anywhere in the sentence | `links.js` which address, and what it honestly cannot do | `launch.js` the tap and the button | `phone.js` his favourites, places, answers, and the five tools for the AI | `siri.js` the door | `recipes.js` the shortcuts.

## Proof marks

maker's link file = the app's own list of addresses that open it. maker's docs = a page of the maker. known, not the maker's = other people wrote it down; try these first on the real phone.

| App | What a link can do in it | Proof |
|---|---|---|
| Spotify | opens, search; Liked Songs, Your Library | [maker's docs](https://developer.spotify.com/documentation/ios/tutorials/content-linking), [maker's link file](https://open.spotify.com/.well-known/apple-app-site-association), [known, not the maker's](https://community.spotify.com/forum/en/discussion/4588477/list-of-basic-uris-for-siri-shortcuts-and-other-apps) |
| Apple Music | opens, search; Library | [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170), [known, not the maker's](https://linklyhq.com/support/apple-music-open-links-in-app), [known, not the maker's](https://music.apple.com/us/search?term=Drake) |
| YouTube | opens, search, a page by its name; Subscriptions, Watch Later, Liked videos, History, Playlists, You ... | [maker's link file](https://www.youtube.com/.well-known/apple-app-site-association), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170), [maker's docs](https://www.youtube.com/@YouTube) |
| YouTube Music | opens, search; Liked Music, Library, History, Explore | [maker's link file](https://music.youtube.com/.well-known/apple-app-site-association), [maker's docs](https://music.youtube.com/search?q=Drake) |
| TikTok | opens, search, a page by its name; Messages, TikTok Shop | [maker's link file](https://www.tiktok.com/.well-known/apple-app-site-association), [maker's docs](https://www.tiktok.com/foryou), [maker's docs](https://www.tiktok.com/discover/air-fryer-recipes) |
| Instagram | opens, search, a page by its name, a new one; Messages, Explore, Reels, Story camera | [maker's link file](https://www.instagram.com/.well-known/apple-app-site-association), [maker's docs](https://developers.facebook.com/docs/instagram-platform/sharing-to-feed), [maker's docs](https://www.instagram.com/instagram/) |
| X | opens, search, words filled in, a page by its name; Messages, Notifications, Bookmarks, Explore | [maker's link file](https://x.com/.well-known/apple-app-site-association), [maker's docs](https://docs.x.com/x-for-websites/web-intents/overview), [maker's docs](https://x.com/search?q=pizza) |
| Snapchat | opens, a page by its name; Spotlight | [maker's link file](https://www.snapchat.com/.well-known/apple-app-site-association), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Discord | opens; Direct Messages, Quests | [maker's link file](https://discord.com/.well-known/apple-app-site-association), [maker's docs](https://docs.discord.com/developers/discord-social-sdk/development-guides/account-linking-on-mobile) |
| Facebook | opens, search, a page by its name; Marketplace, Notifications, Groups, Events, Birthdays, Saved ... | [maker's link file](https://www.facebook.com/.well-known/apple-app-site-association), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170), [maker's docs](https://www.facebook.com/marketplace/) |
| Facebook Marketplace | opens, search | [maker's link file](https://www.facebook.com/.well-known/apple-app-site-association), [maker's docs](https://www.facebook.com/marketplace/search/?query=desk) |
| Messenger | opens | [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| WhatsApp | opens, words filled in | [maker's docs](https://faq.whatsapp.com/5913398998672934), [maker's docs](https://faq.whatsapp.com/425247423114725), [maker's link file](https://wa.me/.well-known/apple-app-site-association) |
| Telegram | opens, a new one; Search, Contacts, Settings, New story | [maker's docs](https://core.telegram.org/api/links), [known, not the maker's](https://github.com/V3sp/iOSAppLinks) |
| Signal | opens | [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Reddit | opens, search, words filled in, a page by its name; Inbox, Chat, Popular, Explore, Answers | [maker's link file](https://www.reddit.com/.well-known/apple-app-site-association), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170), [known, not the maker's](https://stackoverflow.com/questions/32410196/is-there-a-way-to-submit-a-text-post-on-reddit-via-a-url) |
| Threads | opens, search, words filled in, a page by its name; Activity, Saved | [maker's link file](https://www.threads.com/.well-known/apple-app-site-association), [maker's docs](https://developers.facebook.com/documentation/threads/threads-web-intents.md), [maker's docs](https://www.threads.com/@threads) |
| LinkedIn | opens, search, a page by its name; Messages, Jobs, Saved jobs, Notifications, My Network, Games | [maker's link file](https://www.linkedin.com/.well-known/apple-app-site-association), [known, not the maker's](https://github.com/V3sp/iOSAppLinks) |
| Pinterest | opens, search, a page by its name; Ideas | [maker's link file](https://www.pinterest.com/.well-known/apple-app-site-association), [maker's docs](https://www.pinterest.com/search/pins/?q=pizza) |
| Twitch | opens, search, a page by its name; Following, Browse, Drops | [maker's docs](https://dev.twitch.tv/docs/mobile-deeplinks/), [maker's link file](https://www.twitch.tv/.well-known/apple-app-site-association) |
| SoundCloud | opens, search, a page by its name; Likes, Library, Playlists | [maker's link file](https://soundcloud.com/.well-known/apple-app-site-association), [maker's docs](https://soundcloud.com/soundcloud) |
| Shazam | opens; My Music, Concerts | [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170), [maker's link file](https://www.shazam.com/.well-known/apple-app-site-association) |
| Netflix | opens, search; My List, New | [maker's link file](https://www.netflix.com/.well-known/apple-app-site-association), [maker's docs](https://www.netflix.com/) |
| Hulu | opens; Movies, TV, Sports | [maker's link file](https://www.hulu.com/.well-known/apple-app-site-association), [known, not the maker's](https://community.getchannels.com/t/stream-link-urls/36317) |
| Disney+ | opens; Watchlist, Movies, Series, Originals | [maker's link file](https://www.disneyplus.com/.well-known/apple-app-site-association) |
| HBO Max | opens, search; My Stuff, Series, Movies, Sports | [maker's link file](https://play.hbomax.com/.well-known/apple-app-site-association) |
| Prime Video | opens, search; My Stuff, Movies, TV shows | [maker's link file](https://www.primevideo.com/.well-known/apple-app-site-association), [known, not the maker's](https://community.getchannels.com/t/stream-link-urls/36317) |
| Apple TV | opens, search | [known, not the maker's](https://gist.github.com/bartleby/6588aa4782dfb3f1d50c23ce9a4554e3), [known, not the maker's](https://tv.apple.com/us/search?term=dune) |
| ESPN | opens; Watch, College football scores, College football standings, College football rankings | [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170), [known, not the maker's](https://community.getchannels.com/t/stream-link-urls/36317), [maker's link file](https://www.espn.com/.well-known/apple-app-site-association) |
| Podcasts | opens, search | [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170), [known, not the maker's](https://community.getchannels.com/t/stream-link-urls/36317), [known, not the maker's](https://podcasts.apple.com/us/search?term=news) |
| Apple Maps | opens, search, near me, the way; Parked car, My location, Transit map | [maker's docs](https://developer.apple.com/documentation/mapkit/unified-map-urls), [known, not the maker's](https://maps.apple.com/?daddr=pizza&dirflg=w), [known, not the maker's](https://maps.apple.com/place?place-id=parked-car) |
| Google Maps | opens, search, near me, the way; Traffic, Saved lists | [maker's docs](https://developers.google.com/maps/documentation/urls/ios-urlscheme), [maker's docs](https://developers.google.com/maps/documentation/urls/get-started), [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.google.com) |
| Waze | opens, search, the way; Home, Work | [maker's docs](https://developers.google.com/waze/deeplinks), [maker's link file](https://app-site-association.cdn-apple.com/a/v1/waze.com) |
| Uber | opens, a ride; Reserve a ride, Rentals | [maker's docs](https://developer.uber.com/docs/riders/ride-requests/tutorials/deep-links/introduction), [maker's link file](https://app-site-association.cdn-apple.com/a/v1/m.uber.com) |
| Lyft | opens, a ride; Scheduled rides, Promos | [maker's docs](https://github.com/lyft/lyft-iOS-sdk/blob/master/Sources/LyftUI/LyftDeepLink.swift), [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.lyft.com), [known, not the maker's](https://github.com/flexible-agency/react-native-map-link) |
| DoorDash | opens, search; Orders, Cart, Offers, Groceries, Reservations | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.doordash.com), [known, not the maker's](https://www.doordash.com/offers/) |
| Uber Eats | opens, search; Orders, Cart, Deals, Favorites, Order again | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.ubereats.com), [known, not the maker's](https://www.ubereats.com/) |
| Amazon | opens, search; Orders, Cart, Deals, Lists, Buy Again, Returns | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.amazon.com), [known, not the maker's](https://gist.github.com/liamnichols/53069b01da032498bd04), [known, not the maker's](https://gist.github.com/anonymous/c88b45127b58e6e3cc754fb9ac9cea97) |
| Grubhub | opens, search; Orders, Favorites, Deals, Near me | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.grubhub.com), [known, not the maker's](https://gist.github.com/liamnichols/53069b01da032498bd04) |
| Instacart | opens, search; Orders, Stores | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.instacart.com), [known, not the maker's](https://www.instacart.com/) |
| Starbucks | opens; Menu, Stores, Rewards | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.starbucks.com), [known, not the maker's](https://gist.github.com/liamnichols/53069b01da032498bd04) |
| Chipotle | opens | [known, not the maker's](https://app-site-association.cdn-apple.com/a/v1/www.chipotle.com) |
| McDonald's | opens; Menu, Deals | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.mcdonalds.com) |
| Walmart | opens, search; Orders, My items, Lists, Deals | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.walmart.com), [known, not the maker's](https://www.walmart.com/) |
| Target | opens, search; Orders, Weekly Ad, Target Circle | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.target.com), [known, not the maker's](https://www.target.com/) |
| eBay | opens, search; Purchases, Watchlist, Bids and offers, Selling, Cart, Deals ... | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.ebay.com), [known, not the maker's](https://www.ebay.com/deals/), [known, not the maker's](https://gist.github.com/liamnichols/53069b01da032498bd04) |
| Etsy | opens, search; Purchases | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.etsy.com), [known, not the maker's](https://www.etsy.com/osdd.php), [known, not the maker's](https://gist.github.com/liamnichols/53069b01da032498bd04) |
| Best Buy | opens, search; Orders, Cart, Top Deals, Stores | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.bestbuy.com), [known, not the maker's](https://serpapi.com/best-buy-search-api), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Airbnb | opens, search; Trips, Wishlists, Messages, Experiences | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.airbnb.com), [known, not the maker's](https://www.airbnb.com/) |
| Booking.com | opens, search; Trips, Saved, Deals, Flights, Cars | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.booking.com), [maker's link file](https://app-site-association.cdn-apple.com/a/v1/secure.booking.com), [known, not the maker's](https://www.booking.com/cars/index.html) |
| Expedia | opens, search; Trips, Flights, Hotels, Cars, Deals | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.expedia.com), [known, not the maker's](https://serpapi.com/expedia-hotels-api) |
| Yelp | opens, search; Events | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.yelp.com), [known, not the maker's](https://www.yelp.com/opensearch), [known, not the maker's](https://github.com/V3sp/iOSAppLinks) |
| OpenTable | opens, search | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.opentable.com), [known, not the maker's](https://apify.com/muhammadafzal/opentable-scraper) |
| Ticketmaster | opens, search | [known, not the maker's](https://app-site-association.cdn-apple.com/a/v1/www.ticketmaster.com), [known, not the maker's](https://docs.browserless.io/examples/scrape-ticketmaster), [known, not the maker's](https://gist.github.com/liamnichols/53069b01da032498bd04) |
| Venmo | opens | [known, not the maker's](https://github.com/V3sp/iOSAppLinks) |
| Cash App | opens | [known, not the maker's](https://github.com/bhagyas/app-urls) |
| PayPal | opens | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.paypal.com), [known, not the maker's](https://github.com/bhagyas/app-urls) |
| Apple Wallet | opens | [known, not the maker's](https://github.com/bhagyas/app-urls) |
| App Store | opens, search | [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170), [known, not the maker's](https://raw.githubusercontent.com/V3sp/iOSAppLinks/master/README.md) |
| Calendar (say "the ... app") | opens | [known, not the maker's](https://raw.githubusercontent.com/V3sp/iOSAppLinks/master/README.md), [maker's docs](https://support.apple.com/guide/icloud/sign-in-and-use-icloudcom-mm281e3e7d/icloud) |
| Reminders (say "the ... app") | opens | [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170), [maker's docs](https://support.apple.com/guide/icloud/sign-in-and-use-icloudcom-mm281e3e7d/icloud) |
| Notes (say "the ... app") | opens | [known, not the maker's](https://developer.apple.com/forums/thread/723348), [maker's docs](https://support.apple.com/guide/icloud/sign-in-and-use-icloudcom-mm281e3e7d/icloud) |
| Mail (say "the ... app") | opens, words filled in | [maker's docs](https://developer.apple.com/library/archive/featuredarticles/iPhoneURLScheme_Reference/MailLinks/MailLinks.html), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Photos | opens | [known, not the maker's](https://developer.apple.com/forums/thread/723348), [maker's docs](https://support.apple.com/guide/icloud/sign-in-and-use-icloudcom-mm281e3e7d/icloud) |
| Camera | opens | [known, not the maker's](https://raw.githubusercontent.com/V3sp/iOSAppLinks/master/README.md), [known, not the maker's](https://ios.gadgethacks.com/how-to/ios-17-2-includes-50-new-url-schemes-you-can-use-shortcuts-your-iphone-0385465/) |
| Clock | opens; Alarms, Timers, Stopwatch, World Clock | [known, not the maker's](https://raw.githubusercontent.com/V3sp/iOSAppLinks/master/README.md), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Weather (say "the ... app") | opens | [known, not the maker's](https://developer.apple.com/forums/thread/759135), [known, not the maker's](https://raw.githubusercontent.com/V3sp/iOSAppLinks/master/README.md) |
| Health (say "the ... app") | opens | [known, not the maker's](https://raw.githubusercontent.com/V3sp/iOSAppLinks/master/README.md), [known, not the maker's](https://developer.apple.com/forums/thread/61442) |
| Fitness | one shortcut | [maker's docs](https://support.apple.com/guide/shortcuts/run-a-shortcut-from-a-url-apd624386f42/ios) |
| Home (say "the ... app") | opens | [known, not the maker's](https://community.home-assistant.io/t/ios-actionable-notifications-to-open-app/748596) |
| Find My | opens; Items | [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170), [maker's docs](https://support.apple.com/guide/icloud/sign-in-and-use-icloudcom-mm281e3e7d/icloud) |
| Files | opens | [known, not the maker's](https://raw.githubusercontent.com/V3sp/iOSAppLinks/master/README.md), [maker's docs](https://support.apple.com/guide/icloud/sign-in-and-use-icloudcom-mm281e3e7d/icloud) |
| Books | opens | [known, not the maker's](https://raw.githubusercontent.com/V3sp/iOSAppLinks/master/README.md) |
| Apple News (say "the ... app") | opens | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/news.apple.com), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Stocks (say "the ... app") | opens | [known, not the maker's](https://raw.githubusercontent.com/V3sp/iOSAppLinks/master/README.md) |
| Voice Memos | one shortcut | [maker's docs](https://support.apple.com/guide/shortcuts/run-a-shortcut-from-a-url-apd624386f42/ios), [known, not the maker's](https://developer.apple.com/forums/thread/723348) |
| Calculator | one shortcut | [maker's docs](https://support.apple.com/guide/shortcuts/run-a-shortcut-from-a-url-apd624386f42/ios), [known, not the maker's](https://developer.apple.com/forums/thread/723348) |
| Translate | one shortcut | [maker's docs](https://support.apple.com/guide/shortcuts/run-a-shortcut-from-a-url-apd624386f42/ios) |
| Shortcuts | opens, search, a new one; Gallery | [maker's docs](https://support.apple.com/guide/shortcuts/open-create-and-run-a-shortcut-apda283236d7/ios), [maker's docs](https://support.apple.com/guide/shortcuts/open-or-search-the-gallery-from-a-url-apd9c112ca23/ios) |
| Settings (say "the ... app") | opens | [known, not the maker's](https://raw.githubusercontent.com/V3sp/iOSAppLinks/master/README.md), [known, not the maker's](https://developer.apple.com/forums/thread/759900), [maker's docs](https://developer.apple.com/forums/thread/800388) |
| FaceTime | opens | [known, not the maker's](https://raw.githubusercontent.com/V3sp/iOSAppLinks/master/README.md) |
| Phone (say "the ... app") | one shortcut | [maker's docs](https://support.apple.com/guide/shortcuts/run-a-shortcut-from-a-url-apd624386f42/ios), [known, not the maker's](https://developer.apple.com/forums/thread/723348) |
| Messages (say "the ... app") | opens | [maker's docs](https://developer.apple.com/library/archive/featuredarticles/iPhoneURLScheme_Reference/SMSLinks/SMSLinks.html), [known, not the maker's](https://discussions.apple.com/thread/256213344) |
| Passwords | one shortcut | [maker's docs](https://support.apple.com/guide/shortcuts/run-a-shortcut-from-a-url-apd624386f42/ios) |
| Journal (say "the ... app") | opens | [known, not the maker's](https://ios.gadgethacks.com/how-to/ios-17-2-includes-50-new-url-schemes-you-can-use-shortcuts-your-iphone-0385465/) |
| Gmail | opens, words filled in, a new one | [known, not the maker's](https://raw.githubusercontent.com/V3sp/iOSAppLinks/master/README.md), [known, not the maker's](https://www.macstories.net/links/gmail-for-ios-url-scheme/), [known, not the maker's](https://raw.githubusercontent.com/vtourraine/ThirdPartyMailer/main/Sources/ThirdPartyMailer/ThirdPartyMailClient.swift) |
| Google Calendar | opens, words filled in, a new one; Day, Week, Month | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/calendar.google.com), [known, not the maker's](https://raw.githubusercontent.com/InteractionDesignFoundation/add-event-to-calendar-docs/main/services/google.md), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Google Drive | opens, search; Recent, Starred, Shared with me, Trash | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/drive.google.com), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Google Docs | opens, a new one | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/docs.google.com), [maker's docs](https://whats.new/shortcuts/), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Google Sheets | opens, a new one | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/docs.google.com), [maker's docs](https://whats.new/shortcuts/), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Google Photos | opens, search; People, Places, Sharing, Archive, Trash | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/photos.google.com), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Google Translate | opens, search | [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170), [known, not the maker's](https://directory.getdrafts.com/a/2HV) |
| Google | opens, search; Song search | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.google.com), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Chrome | opens, search | [maker's docs](https://chromium.googlesource.com/chromium/src/+/HEAD/docs/ios/opening_links.md) |
| Google Meet | opens, a new one | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/meet.google.com) |
| Zoom | opens, a new one; Join a meeting | [maker's docs](https://developers.zoom.us/docs/meeting-sdk/ios/resource/launch-zoom-client-from-your-app.md), [known, not the maker's](https://zoom.us/join), [known, not the maker's](https://zoom.new) |
| Slack | opens | [maker's docs](https://docs.slack.dev/interactivity/deep-linking/), [maker's link file](https://app-site-association.cdn-apple.com/a/v1/slack.com) |
| Microsoft Teams | one shortcut, words filled in | [maker's docs](https://learn.microsoft.com/en-us/microsoftteams/platform/concepts/build-and-test/deep-link-workflow), [maker's link file](https://app-site-association.cdn-apple.com/a/v1/teams.microsoft.com), [maker's docs](https://support.apple.com/guide/shortcuts/run-a-shortcut-from-a-url-apd624386f42/ios) |
| Outlook | opens, words filled in | [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170), [known, not the maker's](https://raw.githubusercontent.com/vtourraine/ThirdPartyMailer/main/Sources/ThirdPartyMailer/ThirdPartyMailClient.swift) |
| Notion | opens, a new one | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.notion.so), [known, not the maker's](https://thomasjfrank.com/how-to-share-notion-links-that-open-directly-in-the-app/) |
| Todoist | opens, search, words filled in, a new one; Today, Upcoming, Inbox, Projects | [maker's docs](https://developer.todoist.com/api/v1/), [maker's link file](https://app-site-association.cdn-apple.com/a/v1/app.todoist.com) |
| Obsidian (say "the ... app") | opens, search, words filled in, a new one; Daily note, Quick capture | [maker's docs](https://raw.githubusercontent.com/obsidianmd/obsidian-help/master/en/Extending%20Obsidian/Obsidian%20URI.md) |
| Trello | opens | [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Canva | opens; Templates | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.canva.com), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| CapCut | opens | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.capcut.com) |
| GitHub | one shortcut, search; Pull requests, Issues | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/github.com), [known, not the maker's](https://docs.github.com/en/search-github/getting-started-with-searching-on-github/about-searching-on-github), [maker's docs](https://support.apple.com/guide/shortcuts/run-a-shortcut-from-a-url-apd624386f42/ios) |
| ChatGPT | opens, words filled in; Voice, Images, Tasks | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/chatgpt.com), [known, not the maker's](https://www.labnol.org/ai-chatbots-chrome-250130) |
| Claude | opens, words filled in; Code, Artifacts, Usage | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/claude.ai), [maker's docs](https://support.claude.com/en/articles/14898120-open-the-claude-mobile-app-with-a-link), [known, not the maker's](https://www.labnol.org/ai-chatbots-chrome-250130) |
| Gemini | opens; Daily brief | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/gemini.google.com) |
| Perplexity | opens, search, words filled in; Discover, Library | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.perplexity.ai), [known, not the maker's](https://www.labnol.org/ai-chatbots-chrome-250130) |
| Grok | opens, words filled in; Imagine | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/grok.com), [known, not the maker's](https://u2l.ai/tools/grok-prompt-link-generator) |
| TradingView | opens, search | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.tradingview.com) |
| Robinhood | opens, search | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/robinhood.com), [maker's docs](https://robinhood.com/us/en/stocks/AAPL) |
| Coinbase | opens, search; Watchlist, Explore | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.coinbase.com) |
| Kalshi (say "the ... app") | opens; Portfolio, Live, Calendar | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/kalshi.com) |
| Duolingo | opens; Leaderboard, Practice | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.duolingo.com), [known, not the maker's](https://gist.github.com/roachhd/c5d9c9dee45c73568daff94b343f5170) |
| Strava | opens; Record | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/www.strava.com), [known, not the maker's](https://communityhub.strava.com/developers-api-7/documentation-of-strava-deeplinks-3056) |
| Nike Run Club | one shortcut | [maker's docs](https://support.apple.com/guide/shortcuts/run-a-shortcut-from-a-url-apd624386f42/ios) |
| MyFitnessPal | one shortcut; Food diary | [maker's docs](https://support.apple.com/guide/shortcuts/run-a-shortcut-from-a-url-apd624386f42/ios), [known, not the maker's](https://www.myfitnesspal.com/food/diary) |
| Audible | opens, search | [maker's docs](https://www.audible.com/) |
| Kindle | opens | [maker's link file](https://app-site-association.cdn-apple.com/a/v1/read.amazon.com) |
