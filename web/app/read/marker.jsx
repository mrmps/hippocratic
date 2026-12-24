import styles from './test.module.css'

export default function Marker({box}) {
  const [x,y,w,h] = box
  return <span aria-hidden="true" className={styles.marker}
    style={{left:x/3.2+'%',top:y/1.6+'%',width:w/3.2+'%',height:h/1.6+'%'}} />
}
