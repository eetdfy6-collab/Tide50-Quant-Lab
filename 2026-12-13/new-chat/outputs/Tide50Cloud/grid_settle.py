"""Manual paper grid settlement only. Never invoked by regular sync."""
import manage as m
import grid_view as gv

def main():
    g=gv.output(m.call('grid/snapshot'))
    if g['complete']:
        print('本轮网格已经结算。')
        return
    print('仅提前结算 200 U 的独立 BTC 模拟网格，操作后本轮不能重新开启。原波段不受影响。')
    if input('确认请输入 SETTLE-GRID，其他输入取消。').strip()!='SETTLE-GRID':
        print('已取消。')
        return
    r=m.call('grid/settle',{'run':gv.RUN,'mode':'paper','end':g['end'],'confirm':'SETTLE-GRID'})
    assert gv.output(r)['complete'] and not r.get('next')
    print('网格已经结算。')

if __name__=='__main__':
    main()
