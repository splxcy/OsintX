const { test } = require("node:test");
const assert = require("node:assert/strict");
const { classify } = require("../static/classifier.js");

const cases = [
  ["example.invalid", "domain"],
  ["192.0.2.1", "ip"],
  ["2001:db8::1", "ip"],
  ["test@example.invalid", "breach"],
  ["https://example.invalid", "web"],
  ["https://github.com/example/repo", "github"],
  ["@example", "profile"],
  ["999.2.3.4", null],
  ["invalid spaces", null],
  ["", null],
];

for (const [input, expected] of cases) {
  test(`classifies ${JSON.stringify(input)} as ${expected}`, () => {
    assert.equal(classify(input)?.module ?? null, expected);
  });
}
