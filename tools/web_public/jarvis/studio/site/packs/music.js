// A band, a singer, a rapper or a producer: what the page says. Format: README.md
export default {
  id: 'music', say: 'band', thing: 'music', town: 'Nashville',
  names: ['Second Floor Radio', 'Paper Thunder', 'The Borrowed Amps'],
  hero: { h: ['Turn it up. Then come and hear it live.', 'Written at night. Played loud.', 'Three minutes, and you know.'],
    sub: 'New songs out of {town}, made in a small room with the window open. Listen to the newest one, get the next one a day early, or book a night.' },
  go: 'Hear it first', call: 'Book a show', strip: ['New songs first', 'Booking without a middleman', 'Written in {town}', 'One mail per song'], kind: 'page',
  labels: { about: 'About', svc: 'Work with us', why: 'For venues', steps: 'How booking works', gal: 'Pictures', contact: 'Booking', calc: 'What does a show cost?' },
  order: ['songs', 'about', 'mood', 'gal', 'svc', 'quote', 'steps', 'calc', 'why', 'news', 'faq', 'contact'],
  about: { h: 'It started too loud for the neighbors.',
    p: ['There was a room, one good microphone and a rule: nothing goes out that we would skip ourselves. Most songs begin as a voice memo on the way home, and about one in ten survives the week. Those are the ones you hear here.',
      'On stage it gets faster and less polite. If you only know the recordings, you know about half of it, and the other half needs a floor that shakes a little and somebody in the front row who knows the second verse.'] },
  svc: { h: 'Work with us', p: 'Four ways to get the music into your room.', list: [
    { n: 'A full night', t: 'Two sets with a break, our own sound for up to 150 people, and a playlist for before and after. For bars, festivals and gardens with patient neighbors.', from: '900', i: 'music' },
    { n: 'The quiet version', t: 'One or two people, no drums, forty minutes. It fits dinners, galleries and the hour when guests arrive.', from: '400', i: 'mic' },
    { n: 'A song for your film', t: 'Music for a clip, a podcast or a shop. You get the files without vocals too, and a short paper that says what you may do with it.', from: '250', i: 'camera' },
    { n: 'A verse, a beat, a mix', t: 'Send what you have, rough is fine. You get an honest answer first, and then a price.', from: '150', i: 'ball' }] },
  steps: { h: 'How booking works', list: [
    ['Date, place, how many people', 'Three facts, and you hear the same day if it is free.'],
    ['One price, with everything in it', 'Sound, drive, both sets. You see it before you say yes.'],
    ['We call two weeks before', 'Power, parking, load in, when the cake comes.'],
    ['We are there early', 'Set up and quiet an hour before the doors open.']] },
  why: { h: 'For the person who runs the room', list: [
    ['We bring our own sound', 'For up to 150 people. For more, we work with yours and send the list a week earlier.'],
    ['One short list', 'Two outlets, ten by twelve feet, water. That is the whole rider.'],
    ['We tell people', 'Your night stands here and goes out in our mail. Send us the link for tickets.'],
    ['We stop on time', 'If the neighbors want quiet at ten, the last song ends at 9:55.']] },
  more: [
    { id: 'songs', type: 'care', label: 'Songs', what: 'The newest songs with one honest line each', why: { any: 'People decide in the first ten seconds, so the songs stand before the story.' }, h: 'The newest ones', p: 'Example titles. Tell me the real ones, like "the first song is called ...".', list: [
      ['Kitchen Light', 'Written at four in the morning, and you can hear the fridge in the second verse.'],
      ['Half a Tank', 'For the drive home from somebody you should not have visited.'],
      ['Porch Season', 'The only happy one. We checked twice.'],
      ['Say It Slower', 'Recorded in one take, because the second one was worse.']] },
    { id: 'mood', type: 'pick', label: 'Where to start', what: 'Finds the right first song by mood', why: { any: 'A new listener picks a mood faster than a title.' }, h: 'What are you in the mood for?', p: 'One tap, one song.', list: [
      ['Driving at night', 'Half a Tank', 'Windows down, volume where the speakers start to complain.'],
      ['Cooking with friends', 'Porch Season', 'Nobody will talk over it, and everybody will move a little.'],
      ['It was a long week', 'Say It Slower', 'Lie on the floor for this one. It helps.'],
      ['I cannot sleep', 'Kitchen Light', 'You are not the only one awake.']] },
    { id: 'quote', type: 'band', label: 'A line', what: 'One line in large letters', why: { any: 'It is the picture people share.' }, h: 'If you can talk over it, we are playing it wrong.', p: '' }],
  calc: { h: 'What does a show cost?', p: 'A first number before you write.', base: 350, note: 'Example prices, sound included. Small rooms with good people can talk to us.', fields: [
    { k: 'per', q: 'How long do we play?', min: 1, max: 4, step: 0.5, start: 2, unit: 'hours', rate: 260 },
    { k: 'x', q: 'How many of us?', opts: [['One with a guitar', 0.6], ['Two', 0.8], ['Everybody', 1]] },
    { k: 'plus', q: 'Also', opts: [['More than 150 people', 300], ['More than 60 miles away', 120], ['One song you ask for', 60]] }] },
  gal: { h: 'Loud rooms', caps: [] }, area: { h: 'At home in {town}', p: 'And on the road on most weekends. Ask, we like to drive.' },
  faq: [
    ['Where can I hear it?', 'In every usual app. Your links go here as soon as you say them.'],
    ['Can I book you for a wedding?', 'Yes. Quiet for the guests, loud after the cake. Tell us the song for the first dance six weeks before, and we learn it.'],
    ['Do you play covers?', 'A few, and only the ones we can make our own. On a private night about half and half works well.'],
    ['Can I use a song in my video?', 'Ask first, it takes one mail. For small things it is often free, with our name on it.'],
    ['Do you have shirts and records?', 'At the shows, and here as soon as they are printed. Write your size and we keep one for you.'],
    ['How do you work with other artists?', 'Send one song and two sentences. If we hear something for it, we answer within a week, and also if we do not.'],
    ['When is the next show?', 'The dates stand here as soon as they are fixed. People on the list hear a day earlier.']],
  news: ['One mail per song', 'When a song is ready you get it a day early, with the story behind it. And the dates, once they are fixed.'],
  form: { h: 'Booking and everything else', p: 'Date, place and about how many people. You hear the same day if it is free.', what: ['Book a show', 'A wedding or a party', 'A song for a video', 'Make a song together', 'Press', 'Just saying hello'], ask: 'Tell us about the night' },
  hours: [['Mon to Fri', '11 AM to 7 PM'], ['Sat to Sun', 'On stage']],
  offer: ['The song nobody has', 'Leave your mail, and you get one that is not out anywhere. It stays between us.'],
  team: ['The one who sings', 'The one with the strings', 'The one who counts to four'],
};
