import sharp from 'sharp';
import { readFileSync } from 'fs';

const svgBuffer = readFileSync('./public/icon-app.png');

async function generateIcons() {
  // Generate PNG icons
  const sizes = [
    { size: 192, name: 'pwa-192x192.png' },
    { size: 512, name: 'pwa-512x512.png' },
    { size: 180, name: 'apple-touch-icon.png' },
    { size: 32, name: 'favicon.ico' }
  ];

  for (const { size, name } of sizes) {
    await sharp(svgBuffer)
      .resize(size, size)
      .png()
      .toFile(`./public/${name}`);
    console.log(`✅ Generated ${name}`);
  }

  // Generate mask-icon (SVG)
  console.log('✅ Icon generation completed!');
}

generateIcons().catch(console.error);

