from concurrent.futures import Future, ThreadPoolExecutor
from copy import deepcopy
from types import SimpleNamespace
from .X_Platform import Toolkit as UI, Base as _Base
from .X_Table_Edit import _Safe
from .X_Table_State import _Memory

class _Table_Load_Mixin:
    # Prepare bulk state on one worker, then swap it on the GUI thread if still current.
    @_Safe
    def Set_Range_Async(self, Values, Row=0, Column=0, Expand=False, On_Finish=None):
        return self._Start_Load('set_range_async', (Values, Row, Column, Expand), On_Finish)

    @_Safe
    def Import_Async(self, Data, On_Finish=None):
        return self._Start_Load('import_async', (Data,), On_Finish)

    def _Start_Load(self, Name, Arguments, On_Finish):
        if self._Grid is None or self._Update_Depth or self._Editing is not None:
            raise ValueError('Create the sheet and finish any open update batch before loading asynchronously')
        if On_Finish is not None and not callable(On_Finish):
            raise ValueError('On_Finish must be callable')
        self.Cancel_Load()
        self._Load_Generation += 1
        Generation, Revision = self._Load_Generation, self._State_Revision
        Snapshot = {Key:dict(getattr(self, Key)) for Key in self._Map_Names()}
        Configuration = {Key:deepcopy(getattr(self, '_' + Key)) for Key in self._Config}
        Configuration['_Style_Serial'] = self._Style_Serial
        if self._Load_Worker is None:
            self._Load_Worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix='Native_Table')
        post = UI.GetApp().post if _Base == 'WB' else UI.CallAfter
        Completion = Future()
        self._Load_Future = Completion
        if On_Finish is not None:
            Completion.add_done_callback(lambda Result:post(self._Load_Callback, On_Finish, Result))
        Work = self._Load_Worker.submit(self._Prepare_Load, Snapshot, Configuration, Name, Arguments)
        self._Load_Job = Work
        Work.add_done_callback(lambda Result:None if Completion.done() else post(self._Complete_Load, Generation, Revision, Completion, Result, Name, On_Finish))
        return Completion

    def _Prepare_Load(self, Snapshot, Configuration, Name, Arguments):
        Sheet = type(self).__new__(type(self))
        Sheet._Config = dict(self._Config)
        for Key, Value in Configuration.items():
            setattr(Sheet, Key if Key.startswith('_') else '_' + Key, Value)
        Sheet._Model = None
        Sheet._Grid = None
        Sheet._Type = 'Table'
        Errors = []
        Sheet._GUI = SimpleNamespace(Error=lambda Error:Errors.append(str(Error)))
        Sheet._On_Change = False
        Sheet._On_Select = False
        Sheet._Initialize_State()
        Sheet._Style_Serial = Configuration['_Style_Serial']
        for Key, Value in Snapshot.items():
            setattr(Sheet, Key, Value)
        Sheet._Reindex(Snapshot)
        Sheet.Begin_Update()
        Result = Sheet.Import(*Arguments) if Name == 'import_async' else Sheet.Set_Range(*Arguments)
        if not Result:
            raise ValueError(Errors[-1] if Errors else 'Could not prepare sheet data')
        Commands = Sheet._Pending_Commands
        Indexes = ('_Merge_Index', '_Style_Index', '_Merge_Indexed_Count', '_Style_Indexed_Count', '_Range_Key_Rects', '_Range_Appearance_Keys', '_Data_Rows', '_Data_Columns', '_Data_Row_Keys', '_Data_Column_Keys', '_Style_Serial')
        return {'Maps':{Key:getattr(Sheet, Key) for Key in Sheet._Map_Names()}, 'Fields':{Key:getattr(Sheet, '_' + Key) for Key in Sheet._State_Names()}, 'Indexes':{Key:getattr(Sheet, Key) for Key in Indexes}, 'Commands':Commands, 'Bytes':_Memory(Commands)}

    def _Complete_Load(self, Generation, Revision, Completion, Work, Name, On_Finish):
        if Completion.done():
            return
        try:
            if self._Grid is None or Generation != self._Load_Generation:
                raise ValueError('Sheet load was cancelled')
            if Revision != self._State_Revision:
                raise ValueError('Sheet changed while data was loading; prepared data was not applied')
            if self._Editing is not None:
                raise ValueError('A cell edit started while data was loading; prepared data was not applied')
            State = Work.result()
            for Key, Value in State['Maps'].items():
                setattr(self, Key, Value)
            for Key, Value in State['Fields'].items():
                setattr(self, '_' + Key, Value)
            for Key, Value in State['Indexes'].items():
                setattr(self, Key, Value)
            self._State_Revision += 1
            self._Record(State['Commands'], State['Bytes'])
            self._Model._Invalidate()
            self._Queue_Refresh()
            if State['Commands']:
                self._Fire_Change(Name=Name)
            Result = {'Ok':True, 'Error':''}
        except Exception as Error:
            Result = {'Ok':False, 'Error':str(Error)}
        Completion.set_result(Result)
        if Generation == self._Load_Generation:
            self._Load_Job = None

    def _Load_Callback(self, Callback, Completion):
        try:
            Callback({'Ok':False, 'Error':'Sheet load was cancelled'} if Completion.cancelled() else Completion.result())
        except Exception as Error:
            self._GUI.Error(f'{self._Type} -> On_Finish -> {Error}')

    def Cancel_Load(self):
        self._Load_Generation += 1
        if self._Load_Job is not None:
            self._Load_Job.cancel()
            self._Load_Job = None
        if self._Load_Future is not None and not self._Load_Future.done():
            self._Load_Future.set_result({'Ok':False, 'Error':'Sheet load was cancelled'})
            return True
        return False
