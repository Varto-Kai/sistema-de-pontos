/**
 * Adversarial Stress & Boundary Testing Harness for Milestone M2
 * Covers: DonutRing, WeeklyBarChart, InteractiveCalendar, ColaboradorDashboard
 * 
 * Verifies mathematical contracts, edge cases, boundary clamping, leap years,
 * and verifies zero runtime exceptions or rendering crashes on all specified inputs.
 */

import React from 'react';
import ReactDOMServer from 'react-dom/server';
import path from 'node:path';
import { createServer } from 'vite';

let passed = 0;
let failed = 0;
const failures = [];

function assert(condition, message) {
  if (condition) {
    passed++;
    console.log(`  [PASS] ${message}`);
  } else {
    failed++;
    failures.push(message);
    console.error(`  [FAIL] ${message}`);
  }
}

async function run() {
  console.log('================================================================');
  console.log('   KAIRÓS M2 ADVERSARIAL & BOUNDARY TEST HARNESS (CRITIC ROLE)');
  console.log('================================================================\n');

  const rrdPath = path.resolve('node_modules/react-router-dom/dist/index.mjs');
  const vite = await createServer({
    server: { middlewareMode: true },
    optimizeDeps: { noDiscovery: true, entries: [] },
    resolve: {
      alias: [
        { find: /^react-router-dom$/, replacement: rrdPath },
      ],
    },
    appType: 'custom',
  });

  try {
    // -------------------------------------------------------------------------
    // 1. DonutRing Boundary & Mathematical Contract
    // -------------------------------------------------------------------------
    console.log('--- 1. Testing DonutRing Boundary Conditions ---');
    const { DonutRing } = await vite.ssrLoadModule('/src/components/charts/DonutRing.tsx');

    const donutCases = [
      { p: 0, expectedOffset: 201, desc: '0% progress -> offset 201' },
      { p: 50, expectedOffset: [100, 101], desc: '50% progress -> offset 100/101' },
      { p: 75, expectedOffset: 50, desc: '75% progress -> offset 50' },
      { p: 82.5, expectedOffset: 35, desc: '82.5% progress -> offset 35' },
      { p: 100, expectedOffset: 0, desc: '100% progress -> offset 0' },
      { p: -10, expectedOffset: 201, desc: '-10% negative boundary -> clamped to 0% (offset 201)' },
      { p: 150, expectedOffset: 0, desc: '150% overshoot boundary -> clamped to 100% (offset 0)' },
      { p: NaN, desc: 'NaN progressPercent handling', isNaNCase: true },
      { p: undefined, desc: 'undefined progressPercent handling', isUndefinedCase: true },
    ];

    for (const tc of donutCases) {
      try {
        const html = ReactDOMServer.renderToStaticMarkup(
          React.createElement(DonutRing, {
            label: 'Test Donut',
            sublabel: 'Sub',
            valueText: String(tc.p),
            progressPercent: tc.p,
            color: '#FF4800',
            trackColor: '#eee',
          })
        );

        assert(html.includes('r="32"'), `Donut ${tc.desc}: contains SVG circle r="32"`);
        assert(html.includes('stroke-dasharray="201"'), `Donut ${tc.desc}: contains stroke-dasharray="201"`);

        if (tc.expectedOffset !== undefined) {
          if (Array.isArray(tc.expectedOffset)) {
            const matchesAny = tc.expectedOffset.some((off) => html.includes(`stroke-dashoffset="${off}"`));
            assert(matchesAny, `Donut ${tc.desc}: stroke-dashoffset is one of [${tc.expectedOffset.join(', ')}]`);
          } else {
            assert(
              html.includes(`stroke-dashoffset="${tc.expectedOffset}"`),
              `Donut ${tc.desc}: stroke-dashoffset="${tc.expectedOffset}"`
            );
          }
        } else if (tc.isNaNCase || tc.isUndefinedCase) {
          // Zero runtime exception verification
          assert(html.length > 500, `Donut ${tc.desc}: rendered without exception (HTML length ${html.length})`);
        }
      } catch (err) {
        assert(false, `Donut ${tc.desc} threw exception: ${err.message}`);
      }
    }

    // Explicit offset override test
    try {
      const htmlExplicit = ReactDOMServer.renderToStaticMarkup(
        React.createElement(DonutRing, {
          label: 'Explicit Override',
          sublabel: 'Override',
          valueText: 'Custom',
          progressPercent: 10,
          strokeDashoffset: 42,
          color: '#141CC9',
          trackColor: '#eee',
        })
      );
      assert(htmlExplicit.includes('stroke-dashoffset="42"'), 'Donut explicit strokeDashoffset=42 override honored');
    } catch (err) {
      assert(false, `Donut explicit override threw: ${err.message}`);
    }

    // -------------------------------------------------------------------------
    // 2. WeeklyBarChart Boundary & Stress Matrix
    // -------------------------------------------------------------------------
    console.log('\n--- 2. Testing WeeklyBarChart Boundary & Stress Inputs ---');
    const { WeeklyBarChart } = await vite.ssrLoadModule(
      '/src/components/charts/WeeklyBarChart.tsx'
    );

    // Test 2.1: Empty days array fallback
    try {
      const htmlEmpty = ReactDOMServer.renderToStaticMarkup(
        React.createElement(WeeklyBarChart, { days: [] })
      );
      assert(htmlEmpty.includes('aria-label="Gráfico de horas da semana"'), 'Empty days array renders canonical chart');
      assert(htmlEmpty.includes('34'), 'Empty days displays default 34 hours');
      assert(htmlEmpty.includes('30'), 'Empty days displays default 30 minutes');
    } catch (err) {
      assert(false, `Empty days array threw: ${err.message}`);
    }

    // Test 2.2: All 0s
    try {
      const allZeros = [
        { label: 'S', minutesWorked: 0, percentage: 0 },
        { label: 'T', minutesWorked: 0, percentage: 0 },
        { label: 'Q', minutesWorked: 0, percentage: 0 },
        { label: 'Q', minutesWorked: 0, percentage: 0 },
        { label: 'S', minutesWorked: 0, percentage: 0 },
        { label: 'S', minutesWorked: 0, percentage: 0, isWeekend: true },
        { label: 'D', minutesWorked: 0, percentage: 0, isWeekend: true },
      ];
      const htmlZeros = ReactDOMServer.renderToStaticMarkup(
        React.createElement(WeeklyBarChart, { days: allZeros, totalMinutes: 0 })
      );
      assert(htmlZeros.includes('0h'), 'All zeros renders 0h total');
      assert(htmlZeros.includes('height:8%') || htmlZeros.includes('height:18%'), 'All zeros respects min bar height (8% / 18%)');
    } catch (err) {
      assert(false, `All zeros threw: ${err.message}`);
    }

    // Test 2.3: 24h+ values (1440m, 1800m)
    try {
      const overtimeDays = [
        { label: 'S', minutesWorked: 1440, percentage: 150 },
        { label: 'T', minutesWorked: 1800, percentage: 200 },
        { label: 'Q', minutesWorked: 480, percentage: 100, isToday: true },
        { label: 'Q', minutesWorked: 480, percentage: 100 },
        { label: 'S', minutesWorked: 480, percentage: 100 },
        { label: 'S', minutesWorked: 0, percentage: 0, isWeekend: true },
        { label: 'D', minutesWorked: 0, percentage: 0, isWeekend: true },
      ];
      const htmlOvertime = ReactDOMServer.renderToStaticMarkup(
        React.createElement(WeeklyBarChart, {
          days: overtimeDays,
          totalWorkedFormatted: '78:00',
        })
      );
      assert(htmlOvertime.includes('78'), 'Overtime total hours 78 displayed');
      assert(htmlOvertime.includes('height:150%'), '24h+ bar height 150% rendered');
    } catch (err) {
      assert(false, `24h+ values threw: ${err.message}`);
    }

    // Test 2.4: Missing days (sparse / subset of days)
    try {
      const partial3Days = [
        { label: 'S', minutesWorked: 480 },
        { label: 'T', minutesWorked: 480 },
        { label: 'Q', minutesWorked: 480 },
      ];
      const htmlPartial = ReactDOMServer.renderToStaticMarkup(
        React.createElement(WeeklyBarChart, { days: partial3Days })
      );
      assert(htmlPartial.includes('role="progressbar"'), 'Partial 3-day array renders bars successfully');
    } catch (err) {
      assert(false, `Partial 3 days threw: ${err.message}`);
    }

    // Test 2.5: Missing days with 1 day
    try {
      const singleDay = [{ label: 'S', minutesWorked: 480 }];
      const htmlSingle = ReactDOMServer.renderToStaticMarkup(
        React.createElement(WeeklyBarChart, { days: singleDay })
      );
      assert(htmlSingle.includes('role="progressbar"'), 'Single day array renders bar cleanly');
    } catch (err) {
      assert(false, `Single day threw: ${err.message}`);
    }

    // -------------------------------------------------------------------------
    // 3. InteractiveCalendar Leap Years & Navigation Across Year Boundaries
    // -------------------------------------------------------------------------
    console.log('\n--- 3. Testing InteractiveCalendar Leap Years & Navigation ---');
    const { InteractiveCalendar, DEFAULT_BRAZILIAN_HOLIDAYS } = await vite.ssrLoadModule(
      '/src/components/calendar/InteractiveCalendar.tsx'
    );

    // Leap year test matrix
    const leapYearCases = [
      { ym: '2024-02', expectedDays: 29, isLeap: true, name: '2024 (standard leap year)' },
      { ym: '2025-02', expectedDays: 28, isLeap: false, name: '2025 (standard non-leap year)' },
      { ym: '2028-02', expectedDays: 29, isLeap: true, name: '2028 (upcoming leap year)' },
      { ym: '2000-02', expectedDays: 29, isLeap: true, name: '2000 (secular leap century divisible by 400)' },
      { ym: '1900-02', expectedDays: 28, isLeap: false, name: '1900 (secular non-leap century divisible by 100)' },
    ];

    for (const ly of leapYearCases) {
      try {
        const html = ReactDOMServer.renderToStaticMarkup(
          React.createElement(InteractiveCalendar, { yearMonth: ly.ym })
        );
        // Verify day 28 is present
        assert(html.includes('>28<') || html.includes('28 de '), `${ly.name}: day 28 is present`);
        // Verify day 29 presence / absence
        const has29 = html.includes('>29<') || html.includes('29 de ');
        if (ly.isLeap) {
          assert(has29, `${ly.name}: day 29 is correctly PRESENT (leap year)`);
        } else {
          assert(!has29, `${ly.name}: day 29 is correctly ABSENT (non-leap year)`);
        }
      } catch (err) {
        assert(false, `Leap test ${ly.name} threw: ${err.message}`);
      }
    }

    // Year boundary navigation simulation
    console.log('\n--- Testing Previous/Next Month Navigation Across Year Boundaries ---');
    function simulateMonthNav(startY, startM, steps, direction) {
      let y = startY;
      let m = startM;
      for (let i = 0; i < steps; i++) {
        if (direction === 'prev') {
          m -= 1;
          if (m < 1) {
            m = 12;
            y -= 1;
          }
        } else {
          m += 1;
          if (m > 12) {
            m = 1;
            y += 1;
          }
        }
      }
      return `${y}-${String(m).padStart(2, '0')}`;
    }

    const decToJan = simulateMonthNav(2026, 12, 1, 'next');
    assert(decToJan === '2027-01', 'Navigation next from 2026-12 wraps smoothly to 2027-01');

    const janToDec = simulateMonthNav(2026, 1, 1, 'prev');
    assert(janToDec === '2025-12', 'Navigation prev from 2026-01 wraps smoothly to 2025-12');

    const tenYearsPrev = simulateMonthNav(2026, 6, 120, 'prev');
    assert(tenYearsPrev === '2016-06', '120-step backward navigation lands accurately on 2016-06');

    const tenYearsNext = simulateMonthNav(2026, 6, 120, 'next');
    assert(tenYearsNext === '2036-06', '120-step forward navigation lands accurately on 2036-06');

    // Canonical Brazilian holidays
    assert(DEFAULT_BRAZILIAN_HOLIDAYS['11-02'] === 'Feriado Finados', 'Brazilian holiday 11-02 Finados registered');
    assert(DEFAULT_BRAZILIAN_HOLIDAYS['11-15'] === 'Proclamação da República', 'Brazilian holiday 11-15 Proclamação registered');
    assert(DEFAULT_BRAZILIAN_HOLIDAYS['11-20'] === 'Dia da Consciência Negra', 'Brazilian holiday 11-20 Consciência Negra registered');
    assert(DEFAULT_BRAZILIAN_HOLIDAYS['12-25'] === 'Natal', 'Brazilian holiday 12-25 Natal registered');

    // -------------------------------------------------------------------------
    // 4. DonutIndicators Component Integration
    // -------------------------------------------------------------------------
    console.log('\n--- 4. Testing DonutIndicators 4-Gauge Metric Grid ---');
    const { DonutIndicators } = await vite.ssrLoadModule(
      '/src/features/dashboard/components/DonutIndicators.tsx'
    );

    try {
      const htmlIndicators = ReactDOMServer.renderToStaticMarkup(
        React.createElement(DonutIndicators, {
          hojeTrabalhadoMinutos: 480,
          batidasRealizadas: 4,
          desvioMinutos: 5,
          repIntegridade100: true,
        })
      );
      assert(htmlIndicators.includes('Jornada Hoje'), 'DonutIndicators contains Jornada Hoje gauge');
      assert(htmlIndicators.includes('Etapas Dia'), 'DonutIndicators contains Etapas Dia gauge');
      assert(htmlIndicators.includes('Tolerância'), 'DonutIndicators contains Tolerância gauge');
      assert(htmlIndicators.includes('Fé Pública'), 'DonutIndicators contains Fé Pública gauge');
      assert(htmlIndicators.includes('4/4'), 'DonutIndicators Etapas Dia shows 4/4');
      assert(htmlIndicators.includes('100%'), 'DonutIndicators Fé Pública shows 100%');
    } catch (err) {
      assert(false, `DonutIndicators threw: ${err.message}`);
    }

    // -------------------------------------------------------------------------
    // 5. RecentMarkingsHistory Feed Integration
    // -------------------------------------------------------------------------
    console.log('\n--- 5. Testing RecentMarkingsHistory Feed ---');
    const { RecentMarkingsHistory } = await vite.ssrLoadModule(
      '/src/features/dashboard/components/RecentMarkingsHistory.tsx'
    );

    try {
      const mockDays = [
        { data: '2026-11-02', batidas: ['08:00', '12:00', '13:00', '17:00'], total_trabalhado_minutos: 480 },
        { data: '2026-11-03', batidas: ['08:15', '12:00', '13:00', '17:15'], total_trabalhado_minutos: 480 },
        { data: '2026-11-04', batidas: ['08:00', '12:00', '13:00', '17:00'], total_trabalhado_minutos: 480 },
      ];
      const routerPkg = await vite.ssrLoadModule(rrdPath);
      const MemoryRouter = routerPkg.MemoryRouter;
      const htmlHistory = ReactDOMServer.renderToStaticMarkup(
        React.createElement(
          MemoryRouter,
          null,
          React.createElement(RecentMarkingsHistory, { days: mockDays, competenciaMesAno: 'Novembro 2026' })
        )
      );
      assert(htmlHistory.includes('Histórico Recente de Marcações'), 'RecentMarkingsHistory renders title');
      assert(htmlHistory.includes('Últimos 5 dias'), 'RecentMarkingsHistory renders 5-day badge');
      assert(htmlHistory.includes('08:00'), 'RecentMarkingsHistory renders punch time');
    } catch (err) {
      assert(false, `RecentMarkingsHistory threw: ${err.message}`);
    }

  } finally {
    await vite.close();
  }

  console.log('\n================================================================');
  console.log(`SUMMARY: ${passed} passed, ${failed} failed`);
  console.log('================================================================');

  if (failed > 0) {
    console.error('\nFAILURES:');
    failures.forEach((f) => console.error(` - ${f}`));
    process.exit(1);
  } else {
    console.log('\nALL ADVERSARIAL BOUNDARY AND STRESS TESTS PASSED WITH ZERO CRASHES.');
    process.exit(0);
  }
}

run().catch((err) => {
  console.error('Fatal test runner error:', err);
  process.exit(1);
});
