import { createMachine } from 'xstate';

export const commandMachine = createMachine({
  types: {} as { events: { type: 'SEND' } | { type: 'DONE' } | { type: 'UNKNOWN' } },
  initial: 'idle',
  states: {
    idle: { on: { SEND: 'sending', UNKNOWN: 'uncertain' } },
    sending: { on: { DONE: 'idle', UNKNOWN: 'uncertain' } },
    uncertain: { on: { SEND: 'sending', DONE: 'idle' } }
  }
});
