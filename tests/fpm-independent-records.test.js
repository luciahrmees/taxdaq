import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

// A second, simpler implementation: one regression on all towns away from thresholds,
// without the ten folds that scripts/fpm-independent-records.py uses.
const read = (name) => JSON.parse(readFileSync(`data/${name}.json`, "utf8"));
const towns = read("fpm-populations");
const { records } = read("fpm-records");
const results = read("fpm-independent-records");
const thresholds = read("fpm-thresholds").results.thresholds;
const main = thresholds.slice(0, 8);

function solve(rows, y) {
  const k = rows[0].length;
  const m = Array.from({ length: k }, (_, a) => [
    ...Array.from({ length: k }, (_, b) =>
      rows.reduce((sum, r) => sum + r[a] * r[b], a === b ? 1e-9 : 0),
    ),
    rows.reduce((sum, r, i) => sum + r[a] * y[i], 0),
  ]);
  for (let i = 0; i < k; i += 1) {
    const pivot = m[i][i];
    m[i] = m[i].map((v) => v / pivot);
    for (let j = 0; j < k; j += 1)
      if (j !== i) {
        const factor = m[j][i];
        m[j] = m[j].map((v, c) => v - factor * m[i][c]);
      }
  }
  return m.map((r) => r[k]);
}

function justAbove(count, names) {
  const states = [...new Set(towns.code.map((c) => Math.floor(c / 100000)))];
  const high = 50940 * Math.exp(0.03);
  const used = towns.code
    .map((code, i) => ({
      code,
      n: count[i],
      v: names.map((k) => records[k][i]),
    }))
    .filter((t) => t.n > 6792 && t.n <= high && t.v.every((v) => v > 0));
  const line = (t) => [
    1,
    ...t.v.map((v) => Math.log(v / 1000)),
    ...states.slice(1).map((s) => Number(Math.floor(t.code / 100000) === s)),
  ];
  const far = used.filter((t) =>
    thresholds.every((q) => Math.abs(Math.log(t.n / q)) > 0.06),
  );
  const rule = solve(
    far.map(line),
    far.map((t) => Math.log(t.n)),
  );
  const near = (t, sign) =>
    Number(
      main.some((q) => {
        const d = Math.log(t.n / q);
        return sign > 0 ? d > 0 && d <= 0.03 : d <= 0 && d > -0.03;
      }),
    );
  const fit = solve(
    used.map((t) => {
      const size = Math.log(t.n / 20000);
      return [1, near(t, 1), near(t, -1), size, size ** 2];
    }),
    used.map(
      (t) => Math.log(t.n) - line(t).reduce((s, v, j) => s + v * rule[j], 0),
    ),
  );
  return fit[1];
}

test("every record column matches the town list", () => {
  assert.equal(Object.keys(records).length, 15);
  for (const [name, values] of Object.entries(records)) {
    assert.equal(values.length, towns.code.length, name);
    assert.ok(values.filter((v) => v === null).length <= 10, name);
  }
});

test("a separate calculation finds the same gap just above thresholds", () => {
  const then = Object.keys(records).filter((k) => /2010$/.test(k));
  const now = Object.keys(records).filter((k) => /2022$/.test(k));
  assert.equal(then.length + now.length, 10);
  const { census2010, census2022 } = towns.population;
  const pairs = [
    [justAbove(census2022, [...now, ...then]), results.levels["2022"]],
    [justAbove(census2010, then), results.levels["2010"]],
  ];
  for (const [value, saved] of pairs)
    assert.ok(
      Math.abs(value - saved.just_above.estimate) < 0.003,
      `${value} against ${saved.just_above.estimate}`,
    );
});

test("the main test keeps the protocol's stopping rule", () => {
  const gap = results.main.gap.estimate;
  assert.ok(results.placebo.some((p) => p.gap.estimate >= gap));
  assert.match(results.main.verdict, /^no conclusion/);
});

test("counts drawn without a threshold effect show no gap", () => {
  const { runs, ...checks } = results.synthetic;
  for (const [name, { mean, standard_deviation: sd }] of Object.entries(checks))
    assert.ok(Math.abs(mean) < (3 * sd) / Math.sqrt(runs), name);
});
