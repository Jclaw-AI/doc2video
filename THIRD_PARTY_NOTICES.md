# Third-party notices

doc2video (a modified version of Frametell by Sitor AI, see NOTICE) is licensed under the [AGPL-3.0](LICENSE). It is
built on, and the desktop app ships, the open-source software below. Each keeps its own licence and copyright; the full texts are in each package (in the app, under
`Resources/app/node_modules/<package>/`), and the licence comments of code bundled into the app's main process are kept
in `Resources/app/dist/main.js.LEGAL.txt`.

## FFmpeg

The desktop app runs FFmpeg as a separate program in `Resources/bin`. It is not part of doc2video. It is a static
build with no nonfree parts, licensed under the **GNU General Public License v3**. Its licence, version, build
configuration and where to get its source are in `Resources/bin/FFMPEG-NOTICE.txt` and `Resources/bin/COPYING.GPLv3`.

- FFmpeg: <https://ffmpeg.org> (source: <https://ffmpeg.org/releases/>)
- macOS builds: <https://ffmpeg.martin-riedl.de> (build script: <https://git.martin-riedl.de/ffmpeg/build-script>)
- When run from source, doc2video uses the binary from [ffmpeg-static](https://github.com/eugeneware/ffmpeg-static)
  (GPL-3.0-or-later), which the desktop app does not ship.

## Application runtime

| Component | Licence | Source |
| --- | --- | --- |
| Electron (with Chromium and Node.js) | MIT; Chromium's own notices ship in the app as `LICENSES.chromium.html` | <https://github.com/electron/electron> |
| Playwright (playwright-core) | Apache-2.0 | <https://github.com/microsoft/playwright> |
| Hono, @hono/node-server | MIT | <https://github.com/honojs/hono> |
| undici | MIT | <https://github.com/nodejs/undici> |

## Agent and models

| Component | Licence | Source |
| --- | --- | --- |
| pi-ai, pi-agent-core, pi-telemetry | MIT | <https://github.com/earendil-works/pi> |
| Anthropic TypeScript SDK (@anthropic-ai/sdk) | MIT | <https://github.com/anthropics/anthropic-sdk-typescript> |
| OpenAI Node SDK (openai) | Apache-2.0 | <https://github.com/openai/openai-node> |
| Google Gen AI SDK (@google/genai) | Apache-2.0 | <https://github.com/googleapis/js-genai> |
| AWS SDK for JavaScript (Bedrock runtime, Smithy) | Apache-2.0 | <https://github.com/aws/aws-sdk-js-v3> |
| TypeBox | MIT | <https://github.com/sinclairzx81/typebox> |
| partial-json | MIT | <https://github.com/promplate/partial-json-parser-js> |
| http-proxy-agent, https-proxy-agent | MIT | <https://github.com/TooTallNate/proxy-agents> |

The Claude Agent SDK and the Codex SDK are optional runtimes that doc2video does not ship or load by default. If you
install them yourself, their own terms apply.

## Reading your material

| Component | Licence | Source |
| --- | --- | --- |
| unpdf (derived from Mozilla PDF.js) | MIT; PDF.js is Apache-2.0 | <https://github.com/unjs/unpdf> |
| mammoth | BSD-2-Clause | <https://github.com/mwilliamson/mammoth.js> |
| JSZip | MIT (dual-licensed MIT or GPL-3.0-or-later; used under MIT) | <https://github.com/Stuk/jszip> |

## Video engine

| Component | Licence | Source |
| --- | --- | --- |
| three.js (bundled in `packages/engine/vendor/three.js`) | MIT | <https://github.com/mrdoob/three.js> |
| Rough.js | MIT | <https://github.com/pshihn/rough> |
| KaTeX | MIT | <https://github.com/KaTeX/KaTeX> |
| Iconify "logos" set | CC0-1.0 | <https://github.com/iconify/icon-sets> |
| Simple Icons | CC0-1.0 | <https://github.com/simple-icons/simple-icons> |

Brand logos from Iconify and Simple Icons, and the provider marks in the studio (from
[Lobe Icons](https://github.com/lobehub/lobe-icons), MIT; see `packages/ui/src/assets/providers/NOTICE.md`), belong to
their owners and are used only to name the product or provider they stand for.

## Studio interface

| Component | Licence | Source |
| --- | --- | --- |
| React, React DOM | MIT | <https://github.com/facebook/react> |
| Lucide icons (lucide-react) | ISC | <https://github.com/lucide-icons/lucide> |
| clsx | MIT | <https://github.com/lukeed/clsx> |
| Tailwind CSS (generated styles) | MIT | <https://github.com/tailwindlabs/tailwindcss> |

## Fonts

All fonts are under the SIL Open Font License 1.1, distributed through [Fontsource](https://fontsource.org) or the
package named.

| Font | Used in | Source |
| --- | --- | --- |
| LXGW WenKai (霞鹜文楷), via lxgw-wenkai-webfont (MIT) | films | <https://github.com/lxgw/LxgwWenKai> |
| Klee One — Copyright 2020 The Klee Project Authors, via Fontsource | Japanese films | <https://github.com/fontworks-fonts/Klee> |
| Noto Sans JP — Copyright 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source', via Fontsource | Japanese films | <https://github.com/notofonts/noto-cjk> |
| Noto Serif JP — Copyright 2017-2022 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source', via Fontsource | Japanese films | <https://github.com/notofonts/noto-cjk> |
| Caveat | films | <https://github.com/googlefonts/caveat> |
| Fredoka | films | <https://github.com/hafontia-zz/Fredoka> |
| JetBrains Mono | films, studio | <https://github.com/JetBrains/JetBrainsMono> |
| Inter | studio | <https://github.com/rsms/inter> |
| Playfair Display | studio | <https://github.com/clauseggers/Playfair> |

## All runtime npm dependencies by license

Generated with `pnpm licenses list --prod` for 0.2.0. Each package's full license text is in its own folder under
`node_modules/<package>/`.

- `ffmpeg-static` (GPL-3.0-or-later) downloads an FFmpeg binary; doc2video runs it as a separate program. GPL-3.0 and
  AGPL-3.0 may be combined (section 13 of each).
- `jszip` is dual-licensed (MIT or GPL-3.0-or-later); doc2video uses it under MIT.

| License | Packages | Names |
| --- | --- | --- |
| MIT | 149 | `@anthropic-ai/sdk`, `@babel/runtime`, `@derhuerst/http-basic`, `@earendil-works/pi-agent-core`, `@earendil-works/pi-ai`, `@earendil-works/pi-telemetry`, `@hono/node-server`, `@iconify/types`, `@modelcontextprotocol/sdk`, `@stablelib/base64`, `@types/node`, `@types/retry`, `@xmldom/xmldom`, `accepts`, `agent-base`, `ajv`, `ajv-formats`, `argparse`, `base64-js`, `bignumber.js`, `bluebird`, `body-parser`, `bowser`, `buffer-from`, `bytes`, `call-bind-apply-helpers`, `call-bound`, `commander`, `concat-stream`, `content-disposition`, `content-type`, `cookie`, `cookie-signature`, `core-util-is`, `cors`, `cross-spawn`, `data-uri-to-buffer`, `debug`, `depd`, `dunder-proto`, `ee-first`, `encodeurl`, `env-paths`, `es-define-property`, `es-errors`, `es-object-atoms`, `escape-html`, `etag`, `eventsource`, `eventsource-parser`, `express`, `express-rate-limit`, `extend`, `fast-deep-equal`, `fetch-blob`, `finalhandler`, `formdata-polyfill`, `forwarded`, `fresh`, `function-bind`, `get-intrinsic`, `get-proto`, `gopd`, `hachure-fill`, `has-symbols`, `hasown`, `hono`, `http-errors`, `http-proxy-agent`, `http-response-object`, `https-proxy-agent`, `iconv-lite`, `immediate`, `ip-address`, `ipaddr.js`, `is-promise`, `isarray`, `jose`, `json-bigint`, `json-schema-to-ts`, `json-schema-traverse`, `jwa`, `jws`, `katex`, `lie`, `lxgw-wenkai-webfont`, `math-intrinsics`, `media-typer`, `merge-descriptors`, `mime-db`, `mime-types`, `ms`, `negotiator`, `node-domexception`, `node-fetch`, `object-assign`, `object-inspect`, `on-finished`, `p-retry`, `parseurl`, `partial-json`, `path-data-parser`, `path-is-absolute`, `path-key`, `path-to-regexp`, `pkce-challenge`, `points-on-curve`, `points-on-path`, `process-nextick-args`, `progress`, `proxy-addr`, `proxy-agent-negotiate`, `range-parser`, `raw-body`, `readable-stream`, `require-from-string`, `retry`, `roughjs`, `router`, `safe-buffer`, `safer-buffer`, `send`, `serve-static`, `setimmediate`, `shebang-command`, `shebang-regex`, `side-channel`, `side-channel-list`, `side-channel-map`, `side-channel-weakmap`, `standardwebhooks`, `statuses`, `string_decoder`, `toidentifier`, `ts-algebra`, `type-is`, `typebox`, `typedarray`, `underscore`, `undici`, `undici-types`, `unpdf`, `unpipe`, `util-deprecate`, `vary`, `web-streams-polyfill`, `ws`, `xmlbuilder`, `zod` |
| Apache-2.0 | 35 | `@aws-sdk/client-bedrock-runtime`, `@aws-sdk/core`, `@aws-sdk/credential-provider-env`, `@aws-sdk/credential-provider-http`, `@aws-sdk/credential-provider-ini`, `@aws-sdk/credential-provider-login`, `@aws-sdk/credential-provider-node`, `@aws-sdk/credential-provider-process`, `@aws-sdk/credential-provider-sso`, `@aws-sdk/credential-provider-web-identity`, `@aws-sdk/eventstream-handler-node`, `@aws-sdk/middleware-eventstream`, `@aws-sdk/middleware-websocket`, `@aws-sdk/nested-clients`, `@aws-sdk/signature-v4-multi-region`, `@aws-sdk/token-providers`, `@aws-sdk/types`, `@aws-sdk/xml-builder`, `@aws/lambda-invoke-store`, `@google/genai`, `@smithy/core`, `@smithy/credential-provider-imds`, `@smithy/fetch-http-handler`, `@smithy/node-http-handler`, `@smithy/signature-v4`, `@smithy/types`, `caseless`, `ecdsa-sig-formatter`, `gaxios`, `gcp-metadata`, `google-auth-library`, `google-logging-utils`, `long`, `openai`, `playwright-core` |
| BSD-3-Clause | 14 | `@protobufjs/aspromise`, `@protobufjs/base64`, `@protobufjs/codegen`, `@protobufjs/eventemitter`, `@protobufjs/fetch`, `@protobufjs/float`, `@protobufjs/path`, `@protobufjs/pool`, `@protobufjs/utf8`, `buffer-equal-constant-time`, `fast-uri`, `protobufjs`, `qs`, `sprintf-js` |
| ISC | 7 | `inherits`, `isexe`, `once`, `setprototypeof`, `which`, `wrappy`, `zod-to-json-schema` |
| BSD-2-Clause | 5 | `dingbat-to-unicode`, `json-schema-typed`, `lop`, `mammoth`, `option` |
| OFL-1.1 | 3 | `@fontsource/caveat`, `@fontsource/fredoka`, `@fontsource/jetbrains-mono` |
| BSD | 2 | `duck`, `parse-cache-control` |
| CC0-1.0 | 2 | `@iconify-json/logos`, `simple-icons` |
| (MIT AND Zlib) | 1 | `pako` |
| (MIT OR GPL-3.0-or-later) | 1 | `jszip` |
| 0BSD | 1 | `tslib` |
| GPL-3.0-or-later | 1 | `ffmpeg-static` |
| Unlicense | 1 | `fast-sha256` |

## SIL Open Font License 1.1 (full text)

Applies to Klee One, Noto Sans JP, Noto Serif JP and the other fonts listed above. Each font folder under
`packages/engine/styles/_fonts/` also carries its own `LICENSE` with its copyright line.

```text
-----------------------------------------------------------
SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007
-----------------------------------------------------------

PREAMBLE
The goals of the Open Font License (OFL) are to stimulate worldwide
development of collaborative font projects, to support the font creation
efforts of academic and linguistic communities, and to provide a free and
open framework in which fonts may be shared and improved in partnership
with others.

The OFL allows the licensed fonts to be used, studied, modified and
redistributed freely as long as they are not sold by themselves. The
fonts, including any derivative works, can be bundled, embedded,
redistributed and/or sold with any software provided that any reserved
names are not used by derivative works. The fonts and derivatives,
however, cannot be released under any other type of license. The
requirement for fonts to remain under this license does not apply
to any document created using the fonts or their derivatives.

DEFINITIONS
"Font Software" refers to the set of files released by the Copyright
Holder(s) under this license and clearly marked as such. This may
include source files, build scripts and documentation.

"Reserved Font Name" refers to any names specified as such after the
copyright statement(s).

"Original Version" refers to the collection of Font Software components as
distributed by the Copyright Holder(s).

"Modified Version" refers to any derivative made by adding to, deleting,
or substituting -- in part or in whole -- any of the components of the
Original Version, by changing formats or by porting the Font Software to a
new environment.

"Author" refers to any designer, engineer, programmer, technical
writer or other person who contributed to the Font Software.

PERMISSION & CONDITIONS
Permission is hereby granted, free of charge, to any person obtaining
a copy of the Font Software, to use, study, copy, merge, embed, modify,
redistribute, and sell modified and unmodified copies of the Font
Software, subject to the following conditions:

1) Neither the Font Software nor any of its individual components,
in Original or Modified Versions, may be sold by itself.

2) Original or Modified Versions of the Font Software may be bundled,
redistributed and/or sold with any software, provided that each copy
contains the above copyright notice and this license. These can be
included either as stand-alone text files, human-readable headers or
in the appropriate machine-readable metadata fields within text or
binary files as long as those fields can be easily viewed by the user.

3) No Modified Version of the Font Software may use the Reserved Font
Name(s) unless explicit written permission is granted by the corresponding
Copyright Holder. This restriction only applies to the primary font name as
presented to the users.

4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font
Software shall not be used to promote, endorse or advertise any
Modified Version, except to acknowledge the contribution(s) of the
Copyright Holder(s) and the Author(s) or with their explicit written
permission.

5) The Font Software, modified or unmodified, in part or in whole,
must be distributed entirely under this license, and must not be
distributed under any other license. The requirement for fonts to
remain under this license does not apply to any document created
using the Font Software.

TERMINATION
This license becomes null and void if any of the above conditions are
not met.

DISCLAIMER
THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT
OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE
COPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL
DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM
OTHER DEALINGS IN THE FONT SOFTWARE.
```
