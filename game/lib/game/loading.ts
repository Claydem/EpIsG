/** Let React paint progress before synchronous WebGL work; background tabs must not hang. */
export function nextPaint(): Promise<void> {
  return new Promise(resolve => {
    let finished = false;
    let first = 0, second = 0;
    const finish = () => {
      if (finished) return;
      finished = true;
      clearTimeout(timeout);
      cancelAnimationFrame(first);
      cancelAnimationFrame(second);
      resolve();
    };
    const timeout = setTimeout(finish, 100);
    first = requestAnimationFrame(() => { second = requestAnimationFrame(finish); });
  });
}
