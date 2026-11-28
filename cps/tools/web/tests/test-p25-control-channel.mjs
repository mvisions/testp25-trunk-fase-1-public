import assert from 'node:assert/strict';
import {Codeplug} from '../../../js/codeplug/codeplug.js';

const codeplug = new Codeplug();
const controlChannel = Codeplug.newChannel(1);
Object.assign(controlChannel, {
    mode: 'P25',
    rx: 155000000,
    tx: 155000000,
    nac: 0x293,
    rxOnly: true,
});

codeplug.writeChannel(controlChannel);

const saved = codeplug.readChannel(1);
assert.equal(saved.mode, 'P25');
assert.equal(saved.nac, 0x293);
assert.equal(saved.rxOnly, true);
assert.equal(saved.raw[37], 0xA4);
assert.equal(saved.raw[42], 0xA2);
assert.equal(saved.raw[44], 0x93);
assert.equal(saved.raw[51] & 0x04, 0x04);

console.log('P25 control channel mode, NAC, and RX-only flag round-trip: passed');
