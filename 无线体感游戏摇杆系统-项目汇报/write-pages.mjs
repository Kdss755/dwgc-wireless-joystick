export default async ({ slidep, fs }) => {
  const deck = await slidep.open('无线体感游戏摇杆系统-项目汇报.pptx');
  const jobs = [
    [0, '01.slide'], [13, '13.slide'], [14, '15.slide'], [15, '16.slide'], [17, '18.slide'], [18, '19.slide'],
  ];
  for (const [idx, name] of jobs) {
    const r = await deck.page.replace({ pageIndex: idx, dslFile: 'slides/' + name });
    console.log(JSON.stringify({ source: name, ok: r.ok, pageIndex: r.pageIndex, slideCount: r.slideCount }));
  }
};
