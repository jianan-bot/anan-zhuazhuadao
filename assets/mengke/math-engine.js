/*
 * MathDragon Evolution — mathematics helpers used in Paw Island's Mengke Wonderland.
 * Upstream: https://github.com/moshowgame/mathdragon-evolution
 * Commit: 71be7db4646d45eb0ef365496431e10a0021e6a0
 * License: MIT (full notice in LICENSE-MathDragon.txt beside this file).
 *
 * Reused: the upstream addition/subtraction question rules and the step-by-step
 * 「凑十法 / 破十法 / 拆数法」 explanation format (js/questions.js, js/explain.js).
 * Deliberately NOT included: multiplication, division, equations, 100-level
 * generators, timing challenge, or the original SVG mascot.
 */
(function () {
  const rand = (min, max) => Math.floor(Math.random() * (max - min + 1)) + min;
  const shuffle = (arr) => arr.map(v => [Math.random(), v]).sort((a, b) => a[0] - b[0]).map(([, v]) => v);

  // ---------- upstream 加法（只保留 10/20 以内） ----------
  function genAdd(level) {
    if (level === 10 || level === 20) {
      const a = rand(1, level);
      const b = rand(1, level);
      return { a, b, op: '+', answer: a + b };
    }
    throw new Error('Only 10 or 20 level addition is available');
  }

  // ---------- upstream 减法（只保留 10/20 以内） ----------
  function genSub(level) {
    if (level === 10 || level === 20) {
      const a = rand(2, level);
      const b = rand(1, a - 1);
      return { a, b, op: '−', answer: a - b };
    }
    throw new Error('Only 10 or 20 level subtraction is available');
  }

  // ---------- upstream 选项 ----------
  function makeOptions(answer) {
    const opts = new Set([answer]);
    const spread = Math.max(1, Math.round(answer * 0.15));
    const candidates = [1, -1, 2, -2, 10, -10, spread, -spread, rand(1, spread + 2), rand(-spread - 2, -1)];
    shuffle(candidates).forEach(d => {
      const v = answer + d;
      if (opts.size < 4 && v >= 0 && v !== answer) opts.add(v);
    });
    let n = 0;
    while (opts.size < 4) { n++; const v = answer + n; if (!opts.has(v)) opts.add(v); }
    return shuffle([...opts]);
  }

  // ---------- 出题入口（供小马酱乐园使用） ----------
  // module: 'add' | 'sub'；level: 10 | 20；为六岁孩子把结果也限制在「N 以内」。
  function generateQuestions(module, level, count) {
    if (!['add', 'sub'].includes(module) || ![10, 20].includes(level)) throw new Error('Unsupported module or level');
    const seen = new Set();
    const out = [];
    let guard = 0;
    while (out.length < count && guard < count * 400) {
      guard++;
      const q = module === 'add' ? genAdd(level) : genSub(level);
      if (q.answer > level) continue; // 6 岁版把和也控制在 N 以内（比原版更温和）
      const key = `${q.a}${module}${q.b}`;
      if (seen.has(key)) continue;
      seen.add(key);
      out.push({ ...q, options: makeOptions(q.answer) });
    }
    return out;
  }

  function makeQuestion(module, level) {
    const q = generateQuestions(module, level, 1)[0];
    if (!q) throw new Error('Question generation failed');
    return q;
  }

  function questionsFromWrongs(wrongs) {
    return (wrongs || []).map(w => ({ a: w.a, b: w.b, op: w.op, answer: w.answer, options: makeOptions(w.answer) }));
  }

  // ---------- upstream 错题解析：加法 / 减法 ----------
  function buildExplanation(q) {
    if (q.op === '+') return explainAdd(q);
    if (q.op === '−' || q.op === '-') return explainSub(q);
    throw new Error('Only addition and subtraction explanations are available');
  }

  function explainAdd({ a, b, answer }) {
    const steps = [];
    const big = Math.max(a, b), small = Math.min(a, b);
    if (answer <= 10) {
      steps.push({ icon: '🙋', text: `先记住大数 ${big}，再往上数 ${small} 个`, math: '' });
      steps.push({ icon: '👉', text: `接着数：${Array.from({ length: small }, (_, i) => big + i + 1).join('、')}`, math: '' });
      steps.push({ icon: '🎉', text: `所以 ${a} + ${b} 就是`, math: `${a} + ${b} = ${answer}`, final: true });
      return { title: `加法解析：${a} + ${b}`, steps };
    }
    if (answer <= 20) {
      if (big >= 10) {
        const [bt, bo] = splitTensOnes(big);
        steps.push({ icon: '✂️', text: `把 ${big} 拆成 ${bt} 和 ${bo}`, math: `${big} = ${bt} + ${bo}` });
        steps.push({ icon: '1️⃣', text: `个位先加`, math: `${bo} + ${small} = ${bo + small}` });
        steps.push({ icon: '🎉', text: `整十数再加回来`, math: `${bt} + ${bo + small} = ${answer}`, final: true });
        return { title: `拆数法：${a} + ${b}`, steps };
      }
      const toTen = 10 - big, rest = small - toTen;
      steps.push({ icon: '👀', text: `看大数 ${big}，它还差 ${toTen} 就能凑成 10`, math: '' });
      steps.push({ icon: '✂️', text: `把小数 ${small} 拆成 ${toTen} 和 ${rest}`, math: `${small} = ${toTen} + ${rest}` });
      steps.push({ icon: '🧲', text: `先凑十：${big} 加 ${toTen}`, math: `${big} + ${toTen} = 10` });
      steps.push({ icon: '🎉', text: `再加剩下的 ${rest}`, math: `10 + ${rest} = ${answer}`, final: true });
      return { title: `凑十法：${a} + ${b}`, steps };
    }
    throw new Error('Explanation supports sums within 20');
  }

  function explainSub({ a, b, answer }) {
    const steps = [];
    if (a <= 10) {
      const countDown = Array.from({ length: b }, (_, i) => a - i - 1).join('、');
      steps.push({ icon: '🙋', text: `从 ${a} 开始，往回数 ${b} 个`, math: '' });
      steps.push({ icon: '👈', text: `倒数：${countDown}`, math: '' });
      steps.push({ icon: '🎉', text: `数到的最后一个就是答案`, math: `${a} − ${b} = ${answer}`, final: true });
      return { title: `减法解析：${a} − ${b}`, steps };
    }
    const onesA = a % 10;
    if (onesA < b) {
      const rest = a - 10;
      steps.push({ icon: '✂️', text: `把 ${a} 拆成 10 和 ${rest}`, math: `${a} = 10 + ${rest}` });
      steps.push({ icon: '💥', text: `先破十：用 10 去减`, math: `10 − ${b} = ${10 - b}` });
      steps.push({ icon: '🎉', text: `再把另一部分补回来`, math: `${rest} + ${10 - b} = ${answer}`, final: true });
      return { title: `破十法：${a} − ${b}`, steps };
    }
    const [at, ao] = splitTensOnes(a);
    steps.push({ icon: '✂️', text: `把 ${a} 拆成 ${at} 和 ${ao}`, math: `${a} = ${at} + ${ao}` });
    steps.push({ icon: '1️⃣', text: `个位先减`, math: `${ao} − ${b} = ${ao - b}` });
    steps.push({ icon: '🎉', text: `十位不变，合起来`, math: `${at} + ${ao - b} = ${answer}`, final: true });
    return { title: `拆数法：${a} − ${b}`, steps };
  }

  function splitTensOnes(n) {
    const o = n % 10;
    return [n - o, o];
  }

  window.PawMath = { generateQuestions, makeQuestion, buildExplanation, questionsFromWrongs, makeOptionsUpstream: makeOptions };
})();
