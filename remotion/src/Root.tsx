import {Composition} from 'remotion';
import {ShortForm, calculateShortForm} from './ShortForm';

export const RemotionRoot = () => {
  return (
    <>
      <Composition
        id="ShortForm"
        component={ShortForm}
        durationInFrames={60}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{
          fps: 30,
          width: 1080,
          height: 1920,
          durationInFrames: 60,
          stylePack: 'documentary',
          source: '',
          story: {hook: 'Hello there', claim: '', proof: '', story: '', cta: ''},
          captions: [
            {text: 'Hello there', startMs: 0, endMs: 2000, timestampMs: 0, confidence: null},
          ],
          tracks: [],
        }}
        calculateMetadata={calculateShortForm}
      />
    </>
  );
};
