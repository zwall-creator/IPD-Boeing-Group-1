"""
@version: v1.0
@team: Boeing Group 1
@contributors: [Zak Wallace]
"""
from typing import override


class NW_Node:
    DEVICE_TYPES = ('PC', 'Laptop', 'Mobile','Router', 'Switch','Server')
    VALID_CONNECTION_TYPES = ('TCP','UDP')

    def __init__(self, device_type, device_ip, base_sec_level, risk_level, connections = None, current_security_level = None):
        """
        :type device_type: str
        :type device_ip: list<int>
        :type base_sec_level: float
        :type risk_level: float
        :type connections: list< tuple<destination_ip:list<int>, cost:int, bandwidth:int, connection_type:str, source_port:int > >
        :type current_security_level: float or None

        :param device_type: str that states what type of network-connected device is represnted by this node
        :param device_ip: a 4-element list consisting of integers between 0 and 255 (inclusive), acting as a unique identifier
        :param base_sec_level: a float that acts as the default value for this node's security_level field
        :param risk_level: a float that acts as the target value that this node's security_level should be
        :param connections: a list of tuples that contain all info regarding a connection from this node to another node on the network
        """
        # TODO: Check that parameter values are valid
        # check parameter types
        if type(device_type) != str:
            raise TypeError('given device type is not a string')
        if type(device_ip) != list:
            raise TypeError('given device ip is not a list')
        if type(base_sec_level) != float:
            raise TypeError('given base sec_level is not a float')
        if type(risk_level) != float:
            raise TypeError('given risk_level is not a float')
        # it is okay if None is given for connections; assume empty connections list is needed
        if connections is None:
            connections = []
        if type(connections) != list:
            raise TypeError('given connections is not a list')

        # check that given parameters are within proper value ranges
        for byte in device_ip:
            if type(byte) != int:
                raise TypeError('given device ip {} does not contain integers'.format(device_ip))
            if byte < 0 or byte > 255:
                raise ValueError(
                    'given device ip {} does not contain only integers between 0 and 255 (inclusive)'.format(device_ip))

        if type(current_security_level) != float and current_security_level is not None:
            raise TypeError('given current_security_level is not a float or None')

        # Input validation passed, can now instantiate object fields
        self.device_type = device_type
        self.device_ip = device_ip
        self.base_sec_level = base_sec_level
        self.security_level = base_sec_level
        self.risk_level = risk_level
        self.connections = connections

        if current_security_level is not None:
            self.security_level = current_security_level

        # TODO: Add call to function to send update signal to simulation observer

    # def __init__(self, device_type, device_ip, metrics, connections = []):
    #     """
    #     :type device_type: str
    #     :type device_ip: list
    #     :type metrics: dict
    #     :type connections: list< tuple<destination_ip:list<int>, cost:int, bandwidth:int, connection_type:str, source_port:int > >

    #     :param device_type: str that states what type of network-connected device is represnted by this node
    #     :param device_ip: a 4-element list consisting of integers between 0 and 255 (inclusive), acting as a unique identifier
    #     :param metrics: a dictionary that maps node metrics to associated values (base_sec_level, risk_level, current_security_level, etc.)
    #     :param connections: a list of tuples that contain all info regarding a connection from this node to another node on the network
    #     """
    #     #TODO: Check that parameter values are valid
    #     #check parameter types
    #     if type(device_type) != str:
    #         raise TypeError('given device type is not a string')
    #     if type(device_ip) != list:
    #         raise TypeError('given device ip is not a list')
    #     if type(metrics) != dict:
    #         raise TypeError('given metrics is not a dict')
    #     #it is okay if None is given for connections; assume empty connections list is needed
    #     if type(connections) != list:
    #         raise TypeError('given connections is not a list')

    #     #check that given parameters are within proper value ranges
    #     for byte in device_ip:
    #         if type(byte) != int:
    #             raise TypeError('given device ip {} does not contain integers'.format(device_ip))
    #         if byte < 0 or byte > 255:
    #             raise ValueError('given device ip {} does not contain only integers between 0 and 255 (inclusive)'.format(device_ip))

    #     if type(current_security_level) != float and current_security_level is not None:
    #         raise TypeError('given current_security_level is not a float or None')

    #     #Input validation passed, can now instantiate object fields
    #     self.device_type = device_type
    #     self.device_ip = device_ip
    #     self.base_sec_level = base_sec_level
    #     self.security_level = base_sec_level
    #     self.risk_level = risk_level
    #     self.connections = [] if connections == None else connections

    #     if current_security_level is not None:
    #         self.security_level = current_security_level
    #     self.metrics = metrics
    #     self.connections = connections

    def get_metric(self, metric_key):
        """
        Function to fetch the value assigned to a metric with the given key
        :type metric_key: str
        :param metric_key: key of a metric to fetch the value of
        :return: the value of the metric
        """
        if type(metric_key) != str:
            raise TypeError('given metric_key is not a string')
        if metric_key not in self.metrics:
            raise ValueError('given metric_key {} does not exist'.format(metric_key))
        return self.metrics[metric_key]

        #TODO: Add call to function to send update signal to simulation observer

    def set_metric(self, metric_dict:dict):
        """
        Function to replace the current metric dict with the given dictionary
        :type metric_dict: dict
        :param metric_dict: new dict to replace with
        """
        if type(metric_dict) != dict:
            raise TypeError('given metric_dict is not a dict')
        self.metrics = metric_dict

    def add_metric(self, metric_key:str, metric_details:dict):
        """
        Function to add a metric to the current metric dict
        :param metric_key: str key to assign the metric to
        :param metric_details: a dict with the various details regarding the new metric
        :raises: ValueError if metric_key is the same as an already existing key in metric_dict
        """
        if type(metric_key) != str:
            raise TypeError('given metric_key is not a string')
        if type(metric_details) != dict:
            raise TypeError('given metric_details is not a dict')
        if metric_key in self.metrics:
            raise ValueError('given metric_key {} already exists'.format(metric_key))
        self.metrics[metric_key] = metric_details

    def update_metric(self, metric_key:str, metric_details:dict):
        """
        Function to update the current metric dict
        :param metric_key: given metric to update
        :param metric_details: dictionary containing the details of the metric to update
        \nNote: function will update any details with a matching key, or will **Add the key and details to the metric**
        """
        if type(metric_key) != str:
            raise TypeError('given metric_key is not a string')
        if type(metric_details) != dict:
            raise TypeError('given metric_details is not a dict')
        if metric_key not in self.metrics:
            raise ValueError('given metric_key {} does not exist'.format(metric_key))
        #TODO: Maybe change to only modify existing details only, and not add new details
        for key in metric_details:
            self.metrics[metric_key][key] = metric_details[key]


    def __str__(self):
        """
        Returns a string representation of this NW_Node
        :return: a string representation of this NW_Node
        """
        return self.get_state_str()

    def get_state_str(self):
        """
        Creates a universally-designed string representation of the state of this NW_Node for use with external project components
        \n example: \n'PC','255.255.255.255',0.0,1.0,2.0,[(0.0.0.0,1,1,'TCP',24),(1.1.1.1,2,2,'UDP',80)];
        \nThe semicolon acts as the indicator of the end of this node's state string.
        \n NOTE: any value that is NONE or NULL will be represented with the null char ('\\\\0').
        :return: string representation of this NW_Node
        """
        #TODO: Implement exchanging any NONE or NULL values for the null character
        #obtaining string representation of all connections first
        connections = '['
        if len(self.connections) == 0:
            connections += ']'
        for i in range(len(self.connections)):
            connection = self.connections[i]
            connections += ('([{}={}={}={}]@'#IP addr
                            '{}@'#cost
                            '{}@'#bandwidth
                            '{}@'#connection type
                            '{})'#source port number
                            ).format(connection[0][0], connection[0][1], connection[0][2], connection[0][3],
                                     connection[1],
                                     connection[2],
                                     connection[3],connection[4])
            if i != len(self.connections) - 1:
                connections += '&'
            else:
                connections += ']'
        #return the state string of this node
        return ('{}%'#device type
                '[{}&{}&{}&{}]%'#ip address
                '{}%'#base_security_level
                '{}%'#current_security_level
                '{}%'#risk_level
                '{}'#connections list
                ).format(self.device_type,
                         self.device_ip[0],self.device_ip[1],self.device_ip[2],self.device_ip[3],
                         self.base_sec_level,
                         self.security_level,
                         self.risk_level,
                         connections)


    def __gt__(self, other):
        """
        :type other: NW_Node
        :param other: Another NW_Node instance object to compare against this one
        :return: True if THIS NW_Node has a greater security_level than given NW_Node. Returns False otherwise.
        """
        if type(other) == NW_Node:
            if self.security_level > other.security_level:
                return True
            return False
        raise TypeError('given object is not a NW_Node instance, cannot compare')

    def __eq__(self, other):
        """
        :type other: NW_Node
        :param other: Another NW_Node instance object to compare against this one
        :return: True if THIS NW_Node has an equal security_level than given NW_Node. Returns False otherwise.
        """
        #TODO: Update __eq__ to actually check to see if two Nodes are the SAME, not just equal values of security_level
        if type(other) == NW_Node:
            if self.security_level == other.security_level:
                return True
            return False
        raise TypeError('given object is not a NW_Node instance, cannot compare')

    def search_for_connection(self, source_port):
        """
        Searches for a connection that is using the given port number
        :type source_port: int
        :param source_port: number of the port to check for a connection assigned to
        :return: string representation of the connection details if a connection is present, returns None if no matching connection is present
        """
        if type(source_port) != int:
            raise TypeError('source_port should be an integer')
        if source_port < 0:
            raise ValueError('source_port should be a positive integer')
        for connection in self.connections:
            if source_port == connection[4]:
                return '([{},{},{},{}],{},{},{},{})'.format(connection[0][0], connection[0][1], connection[0][2], connection[0][3],
                                                            connection[1],connection[2],connection[3],connection[4])
        return None

    def is_open_port(self, port):
        """
        Checks to see if a given port is currently being used for a connection
        :type port: int
        :param port: number of a port to check the availability of
        :return: True if port not in use, false if currently in use
        """
        if type(port) != int:
            raise TypeError('port should be an integer')
        if port < 0:
            raise ValueError('port should be a positive integer')
        if self.search_for_connection(port) is not None:
            return False
        return True

    def add_connection(self, destination_ip, cost, bandwidth, connection_type, source_port):
        """

        :type destination_ip: list
        :type cost: int
        :type bandwidth: int
        :type connection_type: str
        :type source_port: int

        :param destination_ip:
        :param cost:
        :param bandwidth:
        :param connection_type:
        :param source_port:
        :return:
        """
        #input validation
        if type(destination_ip) != list:
            raise TypeError('destination_ip should be a list')
        if type(cost) != int:
            raise TypeError('cost should be an integer')
        if cost < 0:
            raise ValueError('cost should be a positive integer')
        if type(bandwidth) != int:
            raise TypeError('bandwidth should be an integer')
        if bandwidth < 0:
            raise ValueError('bandwidth should be a positive integer')
        if type(connection_type) != str:
            raise TypeError('connection_type should be a string')
        if connection_type not in NW_Node.VALID_CONNECTION_TYPES:
            raise ValueError('given connection_type is not a valid connection type')
        if type(source_port) != int:
            raise TypeError('source_port should be an integer')
        if source_port < 0:
            raise ValueError('source_port should be a positive integer')
        if not self.is_open_port(source_port):
            raise ValueError('source_port should be a currently open port')
        new_connections = self.connections.copy()
        new_connections.append((destination_ip, cost, bandwidth, connection_type, source_port))
        self.connections = new_connections
        # self.connections.append((destination_ip, cost, bandwidth, connection_type, source_port))

    def remove_connection(self, source_port):
        if type(source_port) != int:
            raise TypeError('source_port should be an integer')
        if source_port < 0:
            raise ValueError('source_port should be a positive integer')
        for i in range(len(self.connections)):
            connection =self.connections[i]
            if connection[4] == source_port:
                return self.connections.pop(i)
        return None

    def get_ip_str(self):
        """
        Creates a user-readable string representation of this NW_Node's IP address
        :return: string instance with this node's IP address
        """
        return '{}.{}.{}.{}'.format(self.device_ip[0],self.device_ip[1],self.device_ip[2],self.device_ip[3])


class NW_Sec_Device(NW_Node):
    DEVICE_TYPES = ('Firewall', 'IPS', 'IDS', 'Router')


    def __init__(self, device_type, device_ip, base_sec_level, risk_level, sec_modifier, covered_devices = [], connections = [], current_security_level = None):
        """
        :type device_type: str
        :type device_ip: list<int>
        :type base_sec_level: float
        :type risk_level: float
        :type sec_modifier: float
        :type covered_devices: list< tuple<ip:list<int>> >
        :type connections: list< tuple< ip:list<int>, cost:int, bandwidth:int, connection_type:str > >

        :param device_type: str that states what type of network-connected device is represented by this node
        :param device_ip: a 4-element list consisting of integers between 0 and 255 (inclusive), acting as a unique identifier
        :param base_sec_level: a float that acts as the default value for this node's security_level field
        :param risk_level: a float that acts as the target value that this node's security_level should be
        :param sec_modifier: a float value that is added to the security_level of all nodes covered by this security device
        :param covered_devices: a list of tuples that contain the ip  address of another node covered by this security device
        :param connections: a list of tuples that contain all info regarding a connection from this node to another node on the network
        """
        if type(device_type) != str:
            raise TypeError('device_type should be a string')
        if device_type not in NW_Sec_Device.DEVICE_TYPES:
            raise ValueError('device_type must be an approved type')
        if type(device_ip) != list:
            raise TypeError('device_ip should be a list')
        for byte in device_ip:
            if type(byte) != int:
                raise TypeError('device_ip bytes should be integers')
            if byte < 0 or byte > 255:
                raise ValueError('device_ip bytes must be between 0 and 255')
        if type(base_sec_level) != float:
            raise TypeError('base_sec_level should be a float')
        if type(risk_level) != float:
            raise TypeError('risk_level should be a float')
        if type(sec_modifier) != float:
            raise TypeError('sec_modifier should be a float')
        if covered_devices is None:
            covered_devices = []
        if type(covered_devices) != list:
            raise TypeError('covered_devices should be a list')
        if connections is None:
            connections = []
        if type(connections) != list:
            raise TypeError('connections should be a list')


        NW_Node.__init__(self, device_type, device_ip, base_sec_level, risk_level, connections,current_security_level)
        self.sec_modifier = sec_modifier
        self.covered_devices = covered_devices

    # def __init__(self, device_type, device_ip, metrics:dict, covered_devices = [], connections = []):
    #     """
    #     :type device_type: str
    #     :type device_ip: list<int>
    #     :type metrics: dict
    #     :type covered_devices: list< tuple<ip:list<int>> >
    #     :type connections: list< tuple< ip:list<int>, cost:int, bandwidth:int, connection_type:str > >

    #     :param device_type: str that states what type of network-connected device is represented by this node
    #     :param device_ip: a 4-element list consisting of integers between 0 and 255 (inclusive), acting as a unique identifier
    #     :param metrics: a dictionary that contains the metrics of this security device
    #     :param covered_devices: a list of tuples that contain the ip  address of another node covered by this security device
    #     :param connections: a list of tuples that contain all info regarding a connection from this node to another node on the network
    #     """
    #     if type(device_type) != str:
    #         raise TypeError('device_type should be a string')
    #     if device_type not in NW_Sec_Device.DEVICE_TYPES:
    #         raise ValueError('device_type must be an approved type')
    #     if type(device_ip) != list:
    #         raise TypeError('device_ip should be a list')
    #     for byte in device_ip:
    #         if type(byte) != int:
    #             raise TypeError('device_ip bytes should be integers')
    #         if byte < 0 or byte > 255:
    #             raise ValueError('device_ip bytes must be between 0 and 255')
    #     if type(metrics) != dict:
    #         raise TypeError('metrics must be a dict')
    #     if covered_devices is None:
    #         covered_devices = []
    #     if type(covered_devices) != list:
    #         raise TypeError('covered_devices should be a list')
    #     if connections is None:
    #         connections = []
    #     if type(connections) != list:
    #         raise TypeError('connections should be a list')


    #     NW_Node.__init__(self, device_type, device_ip, metrics, connections)
    #     self.metrics = metrics
    #     self.sec_modifier = self.metrics['sec_modifier']
    #     self.covered_devices = covered_devices

    @override
    def __str__(self):
        """
        Creates a user-readable string representation of this NW_Sec_Device
        :return: a string representation of this NW_Sec_Device
        """
        retstr = super().__str__() + ', sec_modifier: {}, covered_devices: {}'.format(self.sec_modifier, self.covered_devices)
        return retstr

    @override
    def get_state_str(self):
        """
        Creates a universally-designed string representation of the state of this NW_Sec_Device for use with external project components
        \n example: \n'PC','255.255.255.255',0.0,1.0,2.0,[(0.0.0.0,1,1,'TCP',24),(1.1.1.1,2,2,'UDP',80)];
        \nThe semicolon acts as the indicator of the end of this node's state string.
        \n NOTE: any value that is NONE or NULL will be represented with the null char ('\\\\0').
        :return: string representation of this NW_Node
        """
        #TODO: Implement exchanging any NONE or NULL values for the null character
        coverages = '['
        if len(self.covered_devices) == 0:
            coverages += ']'
        for i in range(len(self.covered_devices)):
            coverage = self.covered_devices[i]
            coverages += '[{}@{}@{}@{}]'.format(coverage[0], coverage[1], coverage[2], coverage[3])
            if i != len(self.covered_devices) - 1:
                coverages += '&'
            else:
                coverages += ']'
        #obtaining string representation of all connections first
        connections = '['
        if len(self.connections) == 0:
            connections += ']'
        for i in range(len(self.connections)):
            connection = self.connections[i]
            connections += ('([{}={}={}={}]@'#IP addr
                            '{}@'#cost
                            '{}@'#bandwidth
                            '{}@'#connection type
                            '{})'#source port number
                            ).format(connection[0][0], connection[0][1], connection[0][2], connection[0][3],
                                     connection[1],
                                     connection[2],
                                     connection[3],connection[4])
            if i != len(self.connections) - 1:
                connections += '&'
            else:
                connections += ']'
        #TODO: Implement obtaining the covered devices string part of the state str
        #return the state string of this node
        return ('{}%'#device type
                '[{}&{}&{}&{}]%'#ip address
                '{}%'#base_security_level
                '{}%'#current_security_level
                '{}%'#risk_level
                '{}%'#sec_modifier
                '{}%'#covered_devices
                '{}'#connections list
                ).format(self.device_type,
                         self.device_ip[0],self.device_ip[1],self.device_ip[2],self.device_ip[3],
                         self.base_sec_level,
                         self.security_level,
                         self.risk_level,
                         self.sec_modifier,
                         coverages,
                         connections)

    #TODO: Add method to add a covered device's ip to self.covered_devices
