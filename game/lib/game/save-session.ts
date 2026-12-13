/** A tab holds this lock until it closes or explicitly releases the session.
 * Hidden tabs keep ownership: pausing a tab must never let another writer silently replace it.
 */
export class SaveSessionError extends Error {
  readonly reason: 'busy' | 'unsupported' | 'inactive';
  constructor(reason: 'busy' | 'unsupported' | 'inactive') {
    super(reason === 'busy'
      ? 'Этот остров уже открыт в другой вкладке. Закройте её и нажмите «Продолжить», чтобы загрузить последние изменения.'
      : reason === 'unsupported'
        ? 'Браузер не поддерживает безопасную работу с сохранениями в нескольких вкладках. Откройте игру в актуальном Chrome, Edge или Firefox.'
        : 'Сессия сохранения не активна. Вернитесь в меню и нажмите «Продолжить».');
    this.name = 'SaveSessionError';
    this.reason = reason;
  }
}

export class SaveSession {
  private unlock: (() => void) | null = null;
  private acquiring: Promise<void> | null = null;
  private finished: Promise<unknown> | null = null;
  get owned() { return this.unlock !== null; }

  acquire(name: string, locks: LockManager | undefined): Promise<void> {
    if (this.owned) return Promise.resolve();
    if (this.acquiring) return this.acquiring;
    if (!locks) return Promise.reject(new SaveSessionError('unsupported'));
    const attempt = new Promise<void>((resolve, reject) => {
      this.finished = locks.request(name, {mode:'exclusive', ifAvailable:true}, lock => {
        if (!lock) { reject(new SaveSessionError('busy')); return; }
        return new Promise<void>(release => { this.unlock=release; resolve(); });
      }).catch(error => { reject(error); });
    });
    this.acquiring=attempt;
    void attempt.then(()=>{this.acquiring=null;},()=>{this.acquiring=null;});
    return attempt;
  }
  assertOwned() {
    if (!this.owned) throw new SaveSessionError('inactive');
  }
  async release() {
    // Also handle unmount while an acquisition callback is queued.
    await this.acquiring?.catch(()=>{});
    const release=this.unlock; this.unlock=null;
    release?.();
    await this.finished;
  }
}
