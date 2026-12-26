// 三個時段的光線設定。sun 是太陽（或月亮）在模型座標的方向：x 沿中正路往東、z 往馬路對面為負。
export const TIMES = {
  day: {
    sun: [-0.62, 0.86, -0.5], sunColor: '#fff0d8', sunPower: 4.4,
    top: '#3f7fc0', mid: '#9cc4e2', low: '#d9e6ea', ambient: 1.0, exposure: 1.0,
    lamps: 0, windows: 0, signs: 0.02, bloom: 0.08,
  },
  dusk: {
    sun: [-0.9, 0.21, -0.42], sunColor: '#ffa05c', sunPower: 4.6,
    top: '#5877ab', mid: '#dcae93', low: '#ffcf96', ambient: 1.15, exposure: 1.3,
    lamps: 0.35, windows: 0.8, signs: 0.7, bloom: 0.24,
  },
  // 夜晚：雲壓得低，被街燈從底下照成暗橘色。地面不反光（試過，看起來假）
  night: {
    sun: [-0.5, 0.75, -0.62], sunColor: '#9aa8cc', sunPower: 0.42,
    top: '#070a12', mid: '#14151f', low: '#46342b', ambient: 4.0, exposure: 1.25,
    lamps: 1, windows: 1.15, signs: 1.15, bloom: 0.42, mist: 1,
  },
};
