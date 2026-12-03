import { expect, test } from 'claude-code/testing'

const PANE = {
  plugin: 'kunden-chats',
  component: 'Pane',
  requestId: 'kunden-chats',
  props: { title: 'Kunden-Chats', isFocused: false, bodyColumns: 50, placement: 'dock', scroll: { offset: 0, bodyRows: 40 }, view: {} },
} as const

const DATEN = {
  gruppen: [
    {
      name: 'Kunde A',
      farbe: '#d9a441',
      chats: [
        { id: 'local_a', titel: 'Angebot schreiben', tag: 'Donnerstag, 3. Dezember 2026', uhr: '04:02', status: 'wartet', notiz: 'Link fehlt' },
        { id: 'local_b', titel: 'Seite heller', tag: 'Mittwoch, 2. Dezember 2026', uhr: '15:57', status: 'erledigt', notiz: '' },
      ],
    },
  ],
}

test('Kunde aufklappen zeigt Wochentag, Status und Notiz; Filter blendet aus', async ($, on) => {
  on('command.register', () => ({ value: { command: 'kunden' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ value: undefined }))
  on('clock.now', () => ({ value: Date.UTC(2026, 11, 3, 3, 5) }))
  on('process.run', () => ({ value: { exitCode: 0, stdout: JSON.stringify(DATEN), stderr: '' } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))

  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })

  expect((await ui.find({ type: 'Text', text: /1 offen/ }))?.text).toContain('1 offen')
  await ui.press({ key: 'k:Kunde A' })
  expect(await ui.find({ type: 'Text', text: /Donnerstag, 3\. Dezember/ })).toBeTruthy()
  expect(await ui.find({ type: 'Text', text: /wartet auf dich: Link fehlt/ })).toBeTruthy()

  await ui.press({ key: 'f:offen' })
  expect(await ui.find({ type: 'Text', text: /Mittwoch/ })).toBeFalsy()
  await ui.unmount()
})

test('kaputte Ausgabe zeigt einen Fehler statt eines alten Stands', async ($, on) => {
  on('command.register', () => ({ value: { command: 'kunden' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ value: undefined }))
  on('clock.now', () => ({ value: Date.UTC(2026, 11, 3, 3, 5) }))
  on('process.run', () => ({ value: { exitCode: 0, stdout: 'kein json', stderr: '' } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))

  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await ui.find({ type: 'Text', text: /Chats nicht lesbar/ })).toBeTruthy()
  await ui.unmount()
})
