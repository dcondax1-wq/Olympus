// A blog or a magazine of one person: what the page says. Format: README.md
export default {
  id: 'blog', say: 'blog', thing: 'post', town: 'Portland',
  names: ['Notes Before Noon', 'The Second Draft', 'Slow Tuesday'],
  hero: { h: ['Read one. You will stay for three.', 'Tried it, broke it, wrote it down.', 'One good post, every Sunday.'],
    sub: 'A {noun} by somebody who tries things first and writes about them afterward. One post each Sunday, short enough for a coffee, with the mistakes left in.' },
  go: 'Get the next one', call: 'Write to me', strip: ['New every Sunday', 'Six minutes to read', 'No pop-ups', 'The mistakes stay in'], kind: 'page',
  labels: { about: 'About', svc: 'What you find here', why: 'How I work', steps: 'Start here', gal: 'Pictures', contact: 'Write to me', calc: 'Work with me' },
  order: ['posts', 'about', 'mood', 'svc', 'gal', 'quote', 'topics', 'why', 'news', 'faq', 'contact'],
  about: { h: 'I got tired of perfect.',
    p: ['Somewhere between the tenth flawless photo and the life story above the recipe I closed the laptop and started a list of things that had really happened to me. What I tried, what it cost, what I would do differently on Monday. That list became this page.',
      'I pay for what I write about, and if something was a gift, it says so in the first line. I answer letters. And if I was wrong, I do not delete the post, I write above it what I know now.'] },
  svc: { h: 'What you find here', p: 'Four kinds of posts, so you know what you get.', list: [
    { n: 'Tried it', t: 'One thing, used for a month, with the receipts. What was good, what broke, and if I would buy it again with my own money.', i: 'check' },
    { n: 'How to', t: 'Steps in the right order, with the one thing that always goes wrong printed in bold. Made to be read with dirty hands.', i: 'book' },
    { n: 'Small stories', t: 'A day that went sideways, a stranger on a train, a kitchen at midnight. No lesson at the end, I promise.', i: 'pen' },
    { n: 'Your questions', t: 'Once a month I answer the best letter in public, without the name. The strange ones are my favorites.', i: 'chat' }] },
  steps: { h: 'New here?', list: [['Take the newest', 'It is always on top.'], ['Then pick a mood', 'The little guide knows the old ones.'], ['Leave your mail', 'One message on Sunday, and nothing else.']] },
  why: { h: 'How I work', list: [
    ['I tried it', 'If I have not used it for at least a few weeks, I do not write about it.'],
    ['Ads look like ads', 'If somebody paid, it stands in the first line, and they do not read it before you do.'],
    ['Old posts are kept fresh', 'Each one shows the day it was last checked. Prices and links go bad faster than bread.']] },
  more: [
    { id: 'posts', type: 'care', label: 'Newest posts', what: 'The newest posts with one honest line each', why: { any: 'A reader decides by titles, so they stand first.' }, h: 'The newest ones', p: 'Example titles. Tell me the real ones, like "the first post is called ...".', list: [
      ['What I had wrong for ten years', 'It was the first step, and everybody else knew.'],
      ['Seven small things I would buy again', 'None of them costs more than thirty dollars. One is a spoon.'],
      ['A Tuesday that went sideways', 'It began with a flat tire and ended with a free dinner.'],
      ['The cheap one against the good one', 'A month with both. The result annoyed me.']] },
    { id: 'mood', type: 'pick', label: 'Where to start', what: 'A guide to the right first post', why: { any: 'An archive scares new readers away, and four buttons do not.' }, h: 'How much time do you have?', p: 'One tap, one post.', list: [
      ['Three minutes', 'A Tuesday that went sideways', 'Good while the water boils.'],
      ['A whole coffee', 'What I had wrong for ten years', 'Sit down for it. You may know the feeling.'],
      ['I want to buy something', 'Seven small things I would buy again', 'Read it before you open the other tab.'],
      ['I want to argue', 'The cheap one against the good one', 'The letters under this one are better than the post.']] },
    { id: 'quote', type: 'band', label: 'A line', what: 'One line in large letters', why: { any: 'It is the picture people share.' }, h: 'The mistakes are the useful part, so I leave them in.', p: '' },
    { id: 'topics', type: 'checks', label: 'Tell me what is next', what: 'Readers tick what they want to read next', why: { any: 'It tells you what to write next, and readers come back to see if it won.' }, h: 'What should I write next?', p: 'Tick what you would read.', list: [
      ['More tests', 'Two things, one month, one winner.'], ['More how to', 'With pictures of every step.'], ['More stories', 'The small, true kind.'], ['Something for beginners', 'From zero, without the special words.'], ['What things really cost', 'All of it, with the parts nobody mentions.'], ['Your place', 'I come and look at how you do it.']], end: 'Send it to me with the button below, I read all of them.' }],
  calc: { h: 'Work with me', p: 'A first number for companies.', base: 180, note: 'Example prices.', fields: [{ k: 'per', q: 'How many posts?', min: 1, max: 8, step: 1, start: 2, unit: 'posts', rate: 240 }, { k: 'x', q: 'What kind?', opts: [['A mention', 0.6], ['A test', 1], ['A test with pictures', 1.3]] }, { k: 'plus', q: 'Also', opts: [['In the Sunday mail', 120], ['The pictures for you', 200]] }] },
  gal: { h: 'From the camera roll', caps: [] }, area: { h: 'Written in {town}', p: 'Mostly at the kitchen table, sometimes on a train.' },
  faq: [
    ['How often is there something new?', 'Every Sunday morning. If a week was too full, there is a short note and no excuse.'],
    ['Is it free?', 'Yes. Some links pay me a few cents if you buy something, and it says so next to them. Your price stays the same.'],
    ['Can I send you something to test?', 'You can ask. I may say no, I may not like it, and I will write either one.'],
    ['Can I use your pictures or a text?', 'A few sentences with a link, always. For a whole post or a picture, write to me first.'],
    ['Can I write for you?', 'Send me the first paragraph, not the idea. I can tell from that.'],
    ['How do I stop the mail?', 'One tap at the bottom of every message. No questions, no sad page.'],
    ['Do you answer letters?', 'Yes, within a week or so. Long ones sometimes become a post, without your name.']],
  news: ['One mail on Sunday', 'The new post, one picture and one thing I found that week. Nothing else, and one tap to stop it.'],
  form: { h: 'Write to me', p: 'I read all of it, mostly on Mondays.', what: ['I have a question', 'I found a mistake', 'I tried it too', 'I want to work with you', 'Just saying hello'], ask: 'Go ahead' },
  hours: [['Sunday', 'New post at 8 AM']],
};
