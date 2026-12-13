/** A chart drag never becomes a purchase, even when dragged back to its origin. */
export class ChartPan {
  private start?:{id:number;x:number;y:number;center:[number,number];cellSize:number};
  moved=false;
  get active(){return !!this.start;}
  begin(id:number,x:number,y:number,center:[number,number],width:number){
    this.start={id,x,y,center:[...center],cellSize:width/31};this.moved=false;
  }
  move(id:number,x:number,y:number):[number,number]|null {
    const s=this.start;if(!s||s.id!==id)return null;
    if(Math.hypot(x-s.x,y-s.y)>8)this.moved=true;
    if(!this.moved)return null;
    return [s.center[0]-Math.round((x-s.x)/s.cellSize),s.center[1]-Math.round((y-s.y)/s.cellSize)];
  }
  end(){this.start=undefined;}
  cancel(){this.start=undefined;this.moved=true;}
}
