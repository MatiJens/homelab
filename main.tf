terraform {
  required_providers {
    libvirt = {
      source = "dmacvicar/libvirt"
    }
  }
}

provider "libvirt" {
    uri = "qemu:///system"
}

variable "node_count" {
    description = "Number of kubernetes wns (wn)"
    type = number
    default = 2
}

resource "libvirt_pool" "project_pool" {
    name = "homelab-pool"
    type = "dir"
    target = {
        path = "/var/lib/libvirt/homelab"
    }
}

resource "libvirt_volume" "ubuntu_image" {
    name = "ubuntu-image.qcow2"
    pool = libvirt_pool.project_pool.name
    target = {
        format = {
            type = "qcow2"
        }
    }

    create = {
        content = {
            url = "https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img"
        }
    }
}

resource "libvirt_volume" "wn_disk" {
    count = var.node_count
    name = "wn-disk-${count.index}.qcow2"
    pool = libvirt_pool.project_pool.name
    capacity = 32212254720

    target = {
        format = {
            type = "qcow2"
        }
    }

    backing_store = {
        path = libvirt_volume.ubuntu_image.path
        format = {
            type = "qcow2"
        }
    }
}

resource "libvirt_volume" "cp_disk" {
    name = "cp-disk.qcow2"
    pool = libvirt_pool.project_pool.name
    capacity = 21474836480

    target = {
        format = {
            type = "qcow2"
        }
    }

    backing_store = {
        path = libvirt_volume.ubuntu_image.path
        format = {
            type = "qcow2"
        }
    }
}

resource "libvirt_cloudinit_disk" "wn_init" {
    count = var.node_count
    name = "wn-init-${count.index}.iso"

    meta_data = yamlencode({
    instance-id    = "kube-wn-${count.index}"
    local-hostname = "kube-wn-${count.index}"
    })

    user_data = templatefile("${path.module}/cloud_init.yaml", {
        vm_hostname = "kube-wn-${count.index}"
        ssh_key = trimspace(file("~/.ssh/id_rsa.pub"))
    })

    network_config = templatefile("${path.module}/network_config.yaml", {
        mac_address = format("52:54:00:00:01:%02x", count.index + 10)
        ip_address = "192.168.122.${count.index + 10}/24"
        gateway = "192.168.122.1"
    })
}

resource "libvirt_cloudinit_disk" "cp_init" {
    name = "cp-init.iso"

    meta_data = yamlencode({
    instance-id    = "kube-cp"
    local-hostname = "kube-cp"
    })

    user_data = templatefile("${path.module}/cloud_init.yaml", {
        vm_hostname = "kube-cp"
        ssh_key = trimspace(file("~/.ssh/id_rsa.pub"))
    })

    network_config = templatefile("${path.module}/network_config.yaml", {
        mac_address = "52:54:00:00:01:09"
        ip_address = "192.168.122.9/24"
        gateway = "192.168.122.1"
    })
}

resource "libvirt_volume" "wn_cloudinit" {
    count = var.node_count
    name = "wn-cloudinit-${count.index}.iso"
    pool = libvirt_pool.project_pool.name

    create = {
        content = {
            url = libvirt_cloudinit_disk.wn_init[count.index].path
        }
    }
}

resource "libvirt_volume" "cp_cloudinit" {
    name = "cp-cloudinit.iso"
    pool = libvirt_pool.project_pool.name

    create = {
        content = {
            url = libvirt_cloudinit_disk.cp_init.path
        }
    }
}

resource "libvirt_domain" "wn_vm" {
    count = var.node_count
    name = "wn-vm-${count.index}"
    memory = "2560"
    memory_unit   = "MiB"
    vcpu = 2
    type = "kvm"
    running = true
    
    cpu = {
        mode = "host-passthrough"
    }

    os = {
        type = "hvm"
        type_arch = "x86_64"
        type_machine = "q35"
    }

    devices = {
        interfaces = [
            {
                type = "network"
                source = {
                    network = {
                        network = "default"
                    }
                }
                model = {
                    type = "virtio"
                }
                mac = {
                    address = format("52:54:00:00:01:%02x", count.index + 10)
                }
            }
        ]
        disks = [
            {
                driver = {
                    name = "qemu"
                    type = "qcow2"
                }
                source = {
                    file = {
                        file = libvirt_volume.wn_disk[count.index].path
                    }
                }
                target = {
                    dev = "vda"
                    bus = "virtio"
                }
            },
            {
                device = "cdrom"
                driver = {
                    name = "qemu"
                    type = "raw"
                }
                source = {
                    file = {
                        file = libvirt_volume.wn_cloudinit[count.index].path
                    }
                }
                target = {
                    dev = "sda"
                    bus = "sata"
                }
            }
        ]
        consoles = [
            {
                type = "pty"
                target = {
                    type = "serial"
                    port = 0
                }
            }
        ]
        graphics = [
            {
                vnc = {
                    auto_port = true
                }
            }
        ]
    }
}

resource "libvirt_domain" "cp_vm" {
    name = "cp-vm"
    memory = "3072"
    memory_unit   = "MiB"
    vcpu = 2
    type = "kvm"
    running = true
    
    cpu = {
        mode = "host-passthrough"
    }

    os = {
        type = "hvm"
        type_arch = "x86_64"
        type_machine = "q35"
    }

    devices = {
        interfaces = [
            {
                type = "network"
                source = {
                    network = {
                        network = "default"
                    }
                }
                model = {
                    type = "virtio"
                }
                mac = {
                    address = "52:54:00:00:01:09"
                }
            }
        ]
        disks = [
            {
                driver = {
                    name = "qemu"
                    type = "qcow2"
                }
                source = {
                    file = {
                        file = libvirt_volume.cp_disk.path
                    }
                }
                target = {
                    dev = "vda"
                    bus = "virtio"
                }
            },
            {
                device = "cdrom"
                driver = {
                    name = "qemu"
                    type = "raw"
                }
                source = {
                    file = {
                        file = libvirt_volume.cp_cloudinit.path
                    }
                }
                target = {
                    dev = "sda"
                    bus = "sata"
                }
            }
        ]
        consoles = [
            {
                type = "pty"
                target = {
                    type = "serial"
                    port = 0
                }
            }
        ]
        graphics = [
            {
                vnc = {
                    auto_port = true
                }
            }
        ]
    }
}