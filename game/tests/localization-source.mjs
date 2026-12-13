import ts from 'typescript';
import fs from 'node:fs';
import path from 'node:path';
const root = path.resolve(import.meta.dirname, '..');
export function sourceStrings() {
  const strings = new Set();
  const files = [
    ...fs
      .readdirSync(path.join(root, 'components/game'))
      .filter((f) => f.endsWith('.tsx'))
      .map((f) => 'components/game/' + f),
    'components/ui/dialog.tsx',
    ...[
      'content',
      'simulation',
      'progression',
      'mentor',
      'difficulty',
      'expansion', 'recovery', 'megaprojects', 'collapse-story', 'campaign-dialogue',
      'order', 'community', 'relocation', 'district-projects',
      'guest-names','deities','disasters','upgrades','media','investigations','guest-experience','campaign',
    ].map((f) => `lib/game/${f}.ts`),
  ];
  const add = (s) => {
    if (/[А-Яа-яЁё]/.test(s)) strings.add(s.replace(/\s+/g, ' ').trim());
  };
  for (const file of files) {
    const source = ts.createSourceFile(
      file,
      fs.readFileSync(path.join(root, file), 'utf8'),
      ts.ScriptTarget.Latest,
      true,
      file.endsWith('tsx') ? ts.ScriptKind.TSX : ts.ScriptKind.TS,
    );
    const visit = (node) => {
      if(ts.isStringLiteral(node)&&['исчезнов','сдел'].includes(node.text))return; // Internal incident matching fragments, never displayed.
      // Explicit bilingual pairs select their own locale, including nested data expressions.
      if(ts.isCallExpression(node)&&ts.isIdentifier(node.expression)&&['L','copy','chapter','page', 'row', 'facility'].includes(node.expression.text))return;
      if(ts.isPropertyAssignment(node)&&node.name?.getText(source)==='ru')return;
      if (
        ts.isStringLiteral(node) ||
        ts.isNoSubstitutionTemplateLiteral(node) ||
        ts.isJsxText(node)
      )
        add(node.text);
      if (ts.isTemplateExpression(node)) {
        add(
          node.head.text +
            node.templateSpans
              .map((s, i) => `{${i}}` + s.literal.text)
              .join(''),
        );
        for (const span of node.templateSpans) visit(span.expression);
        return;
      }
      ts.forEachChild(node, visit);
    };
    visit(source);
  }
  return [...strings].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
}
if (process.argv.includes('--list'))
  console.log(JSON.stringify(sourceStrings(), null, 2));
