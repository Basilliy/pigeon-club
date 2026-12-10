// Перевірка: як типові способи округлення в JavaScript поводяться на прикладах П8.
const cases = [["П8а", 100000, 3072], ["П8б", 246913, 12000], ["П1", 100000, 4350]];
for (const [name, d, s] of cases) {
  const v1 = d * 60 / s;
  const v2 = d / (s / 60);
  console.log(name, "d*60/s =", v1, "| d/(s/60) =", v2,
    "| Math.round(x*100)/100:", Math.round(v1 * 100) / 100, Math.round(v2 * 100) / 100,
    "| toFixed(2):", v1.toFixed(2), v2.toFixed(2));
}
console.log("JSON 1250.00 ->", JSON.stringify(JSON.parse("[1250.00, 1250.0, 1250]")));
