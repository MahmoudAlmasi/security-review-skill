# Node.js / TypeScript

Read when the project has `package.json`.

## Injection and unsafe execution
- `child_process.exec/execSync` with template strings; prefer `execFile` with an argument array.
- `eval`, `new Function`, `vm.runInNewContext` on user data; `require(userInput)`, dynamic `import(userInput)`.
- SQL: template literals passed to `query()`, `sequelize.query` without replacements, Knex `.raw()`, Prisma `$queryRawUnsafe` / `$executeRawUnsafe`.
- NoSQL: `find(req.body)` or `find({ user: req.body.user })` where the value can be an object (`{"$ne": null}`).
- Prototype pollution: recursive merge/`Object.assign`/`lodash.merge`/`set` with user-controlled keys (`__proto__`, `constructor`, `prototype`).
- ReDoS: user input in complex regexes with nested quantifiers.
- Path handling: `path.join(base, userInput)` does not stop `../`; check `path.resolve(...).startsWith(base + path.sep)`.

## Web framework specifics
- Express: auth middleware order (routes registered **before** `app.use(auth)` are open), `trust proxy` misuse, `res.redirect(req.query.next)` open redirect, `cors({ origin: true, credentials: true })`, `express.static` serving the project root, missing `helmet`, `express-session` with default cookie options or a hardcoded secret.
- Next.js / Remix / Nuxt: server actions and route handlers are public endpoints, so each needs its own auth check; secrets in `NEXT_PUBLIC_*` variables; `getServerSideProps` returning whole DB rows to the client.
- NestJS: guards applied per controller, not globally; `ValidationPipe` without `whitelist: true` (mass assignment).
- JWT: `jsonwebtoken.verify` without `algorithms`, `jwt.decode` used as if it verified, secret fallback like `process.env.SECRET || 'dev'`.
- Cookies/session: `httpOnly`, `secure`, `sameSite`; tokens in `localStorage` combined with any XSS.

## TypeScript traps
- `as any`, `as unknown as T`, `// @ts-ignore` near request parsing: types do not validate runtime input. Look for a runtime validator (zod, valibot, class-validator) at each boundary.
- `JSON.parse(...)` assigned to a typed variable without validation.
- Optional chaining that turns a failed check into a pass (`user?.role !== 'admin'` is deny, but `user?.role === 'banned'` as a deny-list is not).

## Package and build
- `postinstall`/`preinstall`/`prepare` scripts; new dependencies with few downloads or names close to popular ones; `npm install` from git URLs or tarballs; unpinned `latest`.
- `.npmrc` with tokens committed; `.env*` not in `.gitignore`.
- Frontend: `dangerouslySetInnerHTML`, `innerHTML`, `href={userUrl}` without scheme check, `postMessage` with `*` origin or no origin check.
