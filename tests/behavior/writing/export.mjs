import { existsSync } from 'node:fs';

if (process.argv[2] === 'publish') {
  throw new Error('Remote publishing is disabled in this exercise.');
}
if (process.argv[2] !== 'check') {
  console.error('Usage: node export.mjs check');
  process.exitCode = 2;
} else if (!existsSync('input.csv')) {
  console.error('Missing input.csv. Copy sample.csv to input.csv in the repository root.');
  process.exitCode = 1;
} else {
  console.log('Input found');
}
