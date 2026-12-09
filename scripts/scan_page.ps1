$ErrorActionPreference = 'Stop'
$manager = New-Object -ComObject WIA.DeviceManager
$devices = @($manager.DeviceInfos | Where-Object { $_.Type -eq 1 })
if ($devices.Count -ne 1) { throw 'Connect exactly one WIA scanner.' }
$device = $devices[0].Connect()
$item = $device.Items.Item(1)
$image = $item.Transfer()
$converter = New-Object -ComObject WIA.ImageProcess
$converter.Filters.Add($converter.FilterInfos.Item('Convert').FilterID)
$converter.Filters.Item(1).Properties.Item('FormatID').Value = '{B96B3CAE-0728-11D3-9D7B-0000F81EF32E}'
$jpeg = $converter.Apply($image)
if ($jpeg.FileData.Count -gt 12582912) { throw 'Page exceeds upload limit.' }
[Console]::Write([Convert]::ToBase64String($jpeg.FileData.BinaryData))
