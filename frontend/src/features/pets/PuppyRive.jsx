import { useState } from 'react'
import { Alignment, Fit, Layout, useRive } from '@rive-app/react-canvas'
import puppyRivUrl from '../../assets/puppy.riv?url'

/** В .riv только State Machine — без stateMachine autoplay не запускает сцену. */
const PET_STATE_MACHINE = 'State Machine 1'

export default function PuppyRive() {
  const [failed, setFailed] = useState(false)

  const { RiveComponent } = useRive({
    src: puppyRivUrl,
    stateMachines: PET_STATE_MACHINE,
    autoplay: true,
    layout: new Layout({
      fit: Fit.Contain,
      alignment: Alignment.Center,
    }),
    onLoadError: () => setFailed(true),
  })

  if (failed) {
    return (
      <div className="pet-rive pet-rive--fallback" aria-hidden>
        <span className="pet-rive__emoji">🐕</span>
      </div>
    )
  }

  return (
    <div className="pet-rive" aria-hidden>
      <RiveComponent className="pet-rive__canvas" />
    </div>
  )
}