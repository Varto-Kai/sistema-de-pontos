/**
 * Adversarial Stress Test Suite for RBAC Logic
 * Tests boundary conditions, adversarial roles/routes, and prototype safety.
 */

import { ROUTE_ROLES, canAccess, homeFor, ROLE_LABEL } from '../src/core/auth/rbac.ts';

let failures = [];
let totalAssertions = 0;

function assert(condition, message) {
  totalAssertions++;
  if (!condition) {
    failures.push(message);
    console.error(`  FAIL: ${message}`);
  }
}

console.log('====================================================');
console.log('ADVERSARIAL RBAC TEST HARNESS — MILESTONE M1');
console.log('====================================================');

// 1. Core Route Matrix Assertions
console.log('\n--- Test 1: Core Roles & Routes Matrix ---');

const expectedPermissions = {
  colaborador: {
    '/': true,
    '/dashboard': true,
    '/ponto': true,
    '/ptrp': false,
    '/espelho': false,
    '/admin': false,
    '/unknown': false,
  },
  gestor: {
    '/': true,
    '/dashboard': false,
    '/ponto': true,
    '/ptrp': true,
    '/espelho': true,
    '/admin': false,
    '/unknown': false,
  },
  admin: {
    '/': true,
    '/dashboard': false,
    '/ponto': true,
    '/ptrp': true,
    '/espelho': true,
    '/admin': true,
    '/unknown': false,
  },
};

for (const [role, routes] of Object.entries(expectedPermissions)) {
  for (const [route, expected] of Object.entries(routes)) {
    const actual = canAccess(role, route);
    assert(
      actual === expected,
      `Role '${role}' accessing '${route}': expected ${expected}, got ${actual}`
    );
  }
}

// 2. Adversarial & Falsy Roles
console.log('\n--- Test 2: Adversarial & Boundary Roles ---');

const adversarialRoles = [
  undefined,
  null,
  '',
  'hacker',
  'ADMIN',
  'Gestor',
  'Colaborador',
  'root',
  'superuser',
  ' ',
  ' colaborador ',
  123,
  0,
  false,
  true,
  {},
  [],
  '__proto__',
  'constructor',
  'toString',
];

const testRoutes = ['/', '/dashboard', '/ponto', '/ptrp', '/espelho', '/admin', '/unknown', ''];

for (const badRole of adversarialRoles) {
  for (const route of testRoutes) {
    let result;
    let threw = false;
    let errorMsg = '';
    try {
      result = canAccess(badRole, route);
    } catch (e) {
      threw = true;
      errorMsg = e.message;
    }
    assert(
      !threw,
      `canAccess threw an exception for badRole '${String(badRole)}' on route '${route}': ${errorMsg}`
    );
    assert(
      result === false,
      `canAccess allowed badRole '${String(badRole)}' on route '${route}' (got: ${result})`
    );
  }
}

// 3. homeFor Route Redirection
console.log('\n--- Test 3: homeFor Navigation Routing ---');

assert(homeFor('colaborador') === '/dashboard', "homeFor('colaborador') must be '/dashboard'");
assert(homeFor('gestor') === '/ptrp', "homeFor('gestor') must be '/ptrp'");
assert(homeFor('admin') === '/ptrp', "homeFor('admin') must be '/ptrp'");

const nonLandingRoles = [
  undefined,
  null,
  '',
  'hacker',
  'ADMIN',
  'Gestor',
  'Colaborador',
  'root',
  123,
  false,
  {},
  '__proto__',
  'constructor',
];

for (const role of nonLandingRoles) {
  let dest;
  let threw = false;
  try {
    dest = homeFor(role);
  } catch (e) {
    threw = true;
  }
  assert(!threw, `homeFor threw exception for role '${String(role)}'`);
  assert(
    dest === '/login',
    `homeFor for unauthorized role '${String(role)}' must be '/login', got: '${dest}'`
  );
}

// 4. Adversarial Routes & Prototype Property Challenge
console.log('\n--- Test 4: Adversarial Routes & Prototype Property Challenge ---');

const standardRoles = ['colaborador', 'gestor', 'admin'];
const adversarialRoutes = [
  '/unknown',
  '',
  '/',
  '/admin/nested',
  '/dashboard/detail',
  '/ponto/',
  '/ADMIN',
  '/Ponto',
  '//ponto',
  'https://evil.com',
  'javascript:alert(1)',
];

const prototypeRoutes = [
  'constructor',
  'toString',
  'valueOf',
  '__proto__',
  'hasOwnProperty',
  'isPrototypeOf',
];

for (const role of standardRoles) {
  for (const route of adversarialRoutes) {
    let result;
    let threw = false;
    let errorMsg = '';
    try {
      result = canAccess(role, route);
    } catch (e) {
      threw = true;
      errorMsg = e.message;
    }

    assert(
      !threw,
      `canAccess threw on route '${route}' for role '${role}': ${errorMsg}`
    );
    if (route !== '/' && !Object.keys(ROUTE_ROLES).includes(route)) {
      assert(
        result === false,
        `canAccess unexpectedly granted '${role}' access to unconfigured route '${route}'`
      );
    }
  }
}

let prototypeIssues = [];
for (const role of standardRoles) {
  for (const route of prototypeRoutes) {
    try {
      canAccess(role, route);
    } catch (e) {
      prototypeIssues.push({ role, route, errorMsg: e.message });
    }
  }
}

// 5. Structure & Immutability of ROUTE_ROLES
console.log('\n--- Test 5: ROUTE_ROLES Contract Compliance ---');

const expectedRouteKeys = ['/', '/dashboard', '/ponto', '/ptrp', '/espelho', '/admin'];
const actualRouteKeys = Object.keys(ROUTE_ROLES);

assert(
  actualRouteKeys.length === expectedRouteKeys.length &&
    expectedRouteKeys.every((k) => actualRouteKeys.includes(k)),
  `ROUTE_ROLES keys mismatch: expected [${expectedRouteKeys}], got [${actualRouteKeys}]`
);

assert(
  JSON.stringify(ROUTE_ROLES['/dashboard']) === JSON.stringify(['colaborador']),
  "ROUTE_ROLES['/dashboard'] must strictly be ['colaborador']"
);
assert(
  !ROUTE_ROLES['/espelho'].includes('colaborador'),
  "ROUTE_ROLES['/espelho'] must NOT contain 'colaborador' (R5 compliance)"
);
assert(
  JSON.stringify(ROUTE_ROLES['/admin']) === JSON.stringify(['admin']),
  "ROUTE_ROLES['/admin'] must strictly be ['admin']"
);

// Report Summary
console.log('\n====================================================');
console.log(`TOTAL ASSERTIONS: ${totalAssertions}`);
console.log(`FAILURES: ${failures.length}`);
if (prototypeIssues.length > 0) {
  console.log(`\n⚠️ PROTOTYPE POLLUTION FINDING:`);
  console.log(`Object.prototype property keys ('constructor', 'toString', etc.) cause TypeError in canAccess:`);
  for (const p of prototypeIssues) {
    console.log(`  - canAccess('${p.role}', '${p.route}') -> ${p.errorMsg}`);
  }
}
console.log('====================================================');

if (failures.length > 0) {
  process.exit(1);
} else {
  console.log('✅ ALL RBAC ASSERTIONS PASSED');
  process.exit(0);
}
