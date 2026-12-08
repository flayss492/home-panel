import { Alignment, Fit, Layout, useRive } from '@rive-app/react-canvas'

export default function PuppyRive() {
  const { RiveComponent } = useRive({
    src: '/puppy.riv',
    autoplay: true,
    layout: new Layout({
      fit: Fit.Contain,
      alignment: Alignment.Center,
    }),
  })

  return (
    <div className="pet-rive" aria-hidden>
      <RiveComponent className="pet-rive__canvas" />
    </div>
  )
}