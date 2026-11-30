// Tashqi sayt havolasini sayt tiliga moslash: npm run test:external-lang
import assert from 'node:assert/strict'
import { localizeExternalUrl as L } from '../app/utils/externalLang.ts'

// lex.uz: prefikssiz — kirillcha; sayt tiliga moslanadi
assert.equal(L('https://lex.uz/docs/4143188', 'uz'), 'https://lex.uz/uz/docs/4143188')
assert.equal(L('https://lex.uz/docs/4143188', 'ru'), 'https://lex.uz/ru/docs/4143188')
assert.equal(L('https://lex.uz/docs/4143188', 'zh'), 'https://lex.uz/en/docs/4143188')
assert.equal(L('https://lex.uz/uz/docs/5', 'ru'), 'https://lex.uz/ru/docs/5')        // «standart» o'zbekcha → sayt tili
assert.equal(L('https://lex.uz/oz/docs/5', 'uz'), 'https://lex.uz/uz/docs/5')        // kirill → lotin
assert.equal(L('https://lex.uz/ru/docs/5', 'uz'), 'https://lex.uz/ru/docs/5')        // muallif ataylab ruschasini qo'ygan
assert.equal(L('https://lex.uz', 'ru'), 'https://lex.uz/ru/')
// HEMIS
assert.equal(L('https://hemis.uzswlu.uz', 'en'), 'https://hemis.uzswlu.uz/en/')
assert.equal(L('https://student.uzswlu.uz/dashboard/login', 'ru'), 'https://student.uzswlu.uz/ru/dashboard/login')
// so'rov va # saqlanadi; oxirgi / ham
assert.equal(L('https://studyin-uzbekistan.uz/universities/35/?a=1#x', 'uz'), 'https://studyin-uzbekistan.uz/uz/universities/35/?a=1#x')
// boshqa saytlar va yaroqsiz havolalar o'zgarmaydi
for (const u of ['https://philmatt.uzswlu.uz/', 'https://t.me/UzSWLU', 'mailto:a@b.uz', '/aloqa', 'not a url'])
  assert.equal(L(u, 'ru'), u)
console.log('EXTERNAL LANG O‘TDI')
