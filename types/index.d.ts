export type Status = 'wartet' | 'pruefen' | 'erledigt' | 'ohne'
export type Chat = { id: string; titel: string; tag: string; uhr: string; status: Status; notiz: string }
export type Gruppe = { name: string; farbe: string; chats: Chat[] }
export type Filter = 'alle' | 'offen' | 'erledigt'

declare module 'claude-code' {
  interface PluginState {
    'kunden-chats': {
      gruppen: Shaped<Gruppe[]>
      stand: string
      filter: Filter
      auf: string[]
      ganz: string[]
    }
  }
}
