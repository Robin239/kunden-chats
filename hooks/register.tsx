import { atom, read, update } from 'claude-code'
import type { Register, EngineInterface } from 'claude-code'

import type { Chat, Filter, Gruppe, Status } from '../types'

const PANE = 'kunden-chats'
const TITEL = 'Kunden-Chats'
const ANFANG = 30 // so viele Chats je Kunde, bis „alle zeigen“ gedrückt wird
// Mods starten ohne HOME und ohne Homebrew im PATH, daher das System-Python mit festem Pfad.
const py = ($: EngineInterface, ...args: string[]) => ['/usr/bin/python3', '-I', `${$.plugin.root}/chat-uebersicht.py`, ...args]

const gruppen = atom({ plugin: 'kunden-chats', key: 'gruppen' } as const, [] as Gruppe[], { shape: 'gruppen-1' })
const stand = atom({ plugin: 'kunden-chats', key: 'stand' } as const, '')
const filter = atom({ plugin: 'kunden-chats', key: 'filter' } as const, 'alle' as Filter)
const auf = atom({ plugin: 'kunden-chats', key: 'auf' } as const, [] as string[])
const ganz = atom({ plugin: 'kunden-chats', key: 'ganz' } as const, [] as string[])

const STATUS: Record<Status, { farbe: string; zeichen: string; text: string }> = {
  wartet: { farbe: '#ff6b5a', zeichen: '●', text: 'wartet auf dich' },
  pruefen: { farbe: '#f2b33d', zeichen: '◐', text: 'zum Prüfen' },
  erledigt: { farbe: '#3fbf7f', zeichen: '✓', text: 'erledigt' },
  ohne: { farbe: '#8a8f98', zeichen: '○', text: 'ohne Status' },
}
const istOffen = (c: Chat) => c.status === 'wartet' || c.status === 'pruefen'
const passt = (f: Filter, c: Chat) => f === 'alle' || (f === 'offen' ? istOffen(c) : c.status === 'erledigt')
const umschalten = (l: string[], x: string) => (l.includes(x) ? l.filter(y => y !== x) : [...l, x])

let laeuft = false
async function holen($: EngineInterface): Promise<void> {
  if (laeuft) return
  laeuft = true
  try {
    const r = await $.process.run(py($, '--json'), { timeoutMs: 30000 })
    if (r.exitCode !== 0) {
      const grund = r.stderr.trim().split('\n').pop() ?? ''
      await update($, stand, () => `Chats nicht lesbar ${grund}`.slice(0, 120))
      return
    }
    const neu = (JSON.parse(r.stdout) as { gruppen: Gruppe[] }).gruppen
    await update($, gruppen, () => neu)
    const d = new Date(await $.clock.now())
    await update($, stand, () => `Stand ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`)
  } catch (err) {
    await update($, stand, () => `Chats nicht lesbar ${String(err)}`.slice(0, 120))
  } finally {
    laeuft = false
  }
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'kunden', description: 'Leiste mit allen Chats je Kunde öffnen' })
    void $.ui.open({ id: PANE, title: TITEL })
    void holen($)
    $.clock.every(60000, () => void holen($))
    return next(e)
  })

  on('command.run', { command: 'kunden' }, async $ => {
    await $.ui.open({ id: PANE, title: TITEL })
    void holen($)
    return { text: 'Kunden-Leiste geöffnet.' }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text, Button } = $.ui.resolve(e)
    const liste = await read($, gruppen)
    const f = await read($, filter)
    const offenAuf = await read($, auf)
    const alleZeigen = await read($, ganz)
    const oeffnen = (id: string) => void $.process.run(['open', `claude://claude.ai/epitaxy/${id}`])
    const seite = async () => void (await $.process.run(py($, '--oeffnen'), { timeoutMs: 30000 }))
    const offenGesamt = liste.reduce((n, g) => n + g.chats.filter(istOffen).length, 0)

    return (
      <Box flexDirection="column" gap={1}>
        <Box flexDirection="row" justifyContent="space-between">
          <Text dimColor>{`${(await read($, stand)) || 'Lade …'} · ${offenGesamt} offen`}</Text>
          <Box flexDirection="row" gap={1}>
            <Button key="neu" plain label="↻" onPress={() => void holen($)} />
            <Button key="seite" plain dimColor label="Als Seite" onPress={() => void seite()} />
          </Box>
        </Box>

        <Box flexDirection="row" gap={1}>
          {(['alle', 'offen', 'erledigt'] as const).map(x => (
            <Button
              key={`f:${x}`}
              variant={f === x ? 'primary' : 'secondary'}
              label={x === 'alle' ? 'Alle' : x === 'offen' ? 'Offen' : 'Erledigt'}
              onPress={() => void update($, filter, () => x)}
            />
          ))}
        </Box>

        {liste.map(g => {
          const chats = g.chats.filter(c => passt(f, c))
          if (chats.length === 0) return null
          const offen = g.chats.filter(istOffen).length
          const zu = !offenAuf.includes(g.name)
          const zeigen = alleZeigen.includes(g.name) ? chats : chats.slice(0, ANFANG)
          let tag = ''
          return (
            <Box flexDirection="column">
              <Button key={`k:${g.name}`} plain onPress={() => void update($, auf, l => umschalten(l, g.name))}>
                <Text bold color={g.farbe}>{`${zu ? '▸' : '▾'} ${g.name}`}</Text>
                <Text dimColor>{`  ${chats.length}`}</Text>
                {offen > 0 && <Text color={STATUS.wartet.farbe}>{` · ${offen} offen`}</Text>}
              </Button>
              {!zu &&
                zeigen.map(c => {
                  const s = STATUS[c.status]
                  const kopf = c.tag !== tag
                  tag = c.tag
                  return (
                    <Box flexDirection="column" paddingLeft={2}>
                      {kopf && <Text bold color={g.farbe}>{c.tag}</Text>}
                      <Button key={`c:${c.id}`} plain onPress={() => oeffnen(c.id)}>
                        <Text color={s.farbe}>{`${s.zeichen} `}</Text>
                        <Text dimColor>{`${c.uhr} `}</Text>
                        {c.titel}
                      </Button>
                      {istOffen(c) && c.notiz && (
                        <Box paddingLeft={2}>
                          <Text dimColor wrap="wrap">{`${s.text}: ${c.notiz}`}</Text>
                        </Box>
                      )}
                    </Box>
                  )
                })}
              {!zu && chats.length > ANFANG && (
                <Box paddingLeft={2}>
                  <Button
                    key={`g:${g.name}`}
                    plain
                    dimColor
                    label={alleZeigen.includes(g.name) ? 'weniger zeigen' : `alle ${chats.length} zeigen`}
                    onPress={() => void update($, ganz, l => umschalten(l, g.name))}
                  />
                </Box>
              )}
            </Box>
          )
        })}
        {liste.length === 0 && <Text dimColor>Noch keine Chats geladen.</Text>}
      </Box>
    )
  })
}
